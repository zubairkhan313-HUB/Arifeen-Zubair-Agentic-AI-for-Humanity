import json
import os
import re

from dotenv import load_dotenv
from google import genai

from database import models

# Load GEMINI_API_KEY from the project's .env file.
load_dotenv()

GEMINI_MODEL = "gemini-3.5-flash-lite"


def _local_findings(complaint: str):
    """Safe fallback used if Gemini is not configured or unavailable."""
    text = complaint.lower()
    findings = []

    if "black screen" in text or "screen" in text or "display" in text:
        findings.append("Possible display or display-connection issue")
    if "water" in text or "liquid" in text:
        findings.append(
            "Possible liquid exposure; power down and inspect before charging"
        )
    if "vibrat" in text or "notification" in text:
        findings.append(
            "Device may still be powering on despite display symptoms"
        )
    if "charg" in text or "battery" in text:
        findings.append("Possible charging-path or battery issue")

    if not findings:
        findings = ["More information and technician inspection are required"]

    return findings


def _gemini_analysis(x, inventory_matches):
    """Ask Gemini for preliminary repair triage. Returns None if unavailable."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None

    inventory_text = json.dumps(inventory_matches, ensure_ascii=False)
    prompt = f"""
You are the preliminary repair-triage assistant inside KAARIGAR OS,
a repair-shop management system.

Analyze the customer complaint below. Do not claim certainty, do not invent
measurements or tests, and do not tell the user that a repair is confirmed.
A qualified technician must inspect the device before any diagnosis or repair.

Return ONLY valid JSON with exactly these keys:
{{
  "findings": ["short possible cause or inspection point"],
  "recommended_checks": ["safe technician check"],
  "customer_summary": "one short, polite explanation for the customer",
  "urgency": "low, medium, or high"
}}

Rules:
- Give 2 to 4 concise findings where possible.
- If liquid damage is mentioned, advise not to charge or power on the device.
- Never recommend opening a device to an unqualified customer.
- Do not promise a price or repair time.
- Use the inventory list only to identify possibly relevant parts; stock does
  not prove a part is faulty or that a repair can be completed.

Customer name: {x.customer_name}
Device: {x.device}
Complaint: {x.complaint}
Available potentially relevant inventory: {inventory_text}
""".strip()

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
        )
        raw_text = (response.text or "").strip()
        if not raw_text:
            return None

        # Be tolerant if the model wraps JSON in Markdown fences.
        raw_text = re.sub(r"^```(?:json)?\s*", "", raw_text, flags=re.IGNORECASE)
        raw_text = re.sub(r"\s*```$", "", raw_text)
        result = json.loads(raw_text)

        findings = result.get("findings")
        if not isinstance(findings, list) or not findings:
            return None

        return {
            "findings": [str(item)[:300] for item in findings[:5]],
            "recommended_checks": [
                str(item)[:300]
                for item in result.get("recommended_checks", [])[:5]
            ],
            "customer_summary": str(
                result.get("customer_summary", "A technician should inspect the device.")
            )[:1000],
            "urgency": (
                result.get("urgency")
                if result.get("urgency") in ("low", "medium", "high")
                else "medium"
            ),
        }
    except Exception:
        # Do not expose API details or secrets to the website response.
        return None


def process_complaint(db, x):
    inventory_matches = []

    for item in db.query(models.InventoryItem).all():
        if any(
            keyword in item.name.lower()
            for keyword in ("display", "screen", "battery", "charging")
        ):
            inventory_matches.append(
                {
                    "name": item.name,
                    "quantity": item.quantity,
                    "unit_price": item.unit_price,
                }
            )

    ai_result = _gemini_analysis(x, inventory_matches)

    if ai_result:
        findings = ai_result["findings"]
        payload = {
            "customer_name": x.customer_name,
            "customer_phone": x.customer_phone,
            "device": x.device,
            "issue": x.complaint,
            "findings": findings,
            "recommended_checks": ai_result["recommended_checks"],
            "customer_summary": ai_result["customer_summary"],
            "urgency": ai_result["urgency"],
            "inventory_matches": inventory_matches,
            "notice": (
                "AI-generated preliminary decision support only. "
                "A qualified technician must verify all findings."
            ),
        }
        agent_mode = "gemini"
        message = "Gemini analysis prepared. Review it before creating the repair job."
    else:
        findings = _local_findings(x.complaint)
        payload = {
            "customer_name": x.customer_name,
            "customer_phone": x.customer_phone,
            "device": x.device,
            "issue": x.complaint,
            "findings": findings,
            "recommended_checks": [
                "Record the device condition and perform a technician inspection."
            ],
            "customer_summary": (
                "We have recorded your complaint. A technician will inspect "
                "the device and confirm the cause before repair."
            ),
            "urgency": "medium",
            "inventory_matches": inventory_matches,
            "notice": (
                "Local fallback analysis: Gemini was not available. "
                "A qualified technician must verify all findings."
            ),
        }
        agent_mode = "local_rules_fallback"
        message = (
            "Fallback analysis prepared. Check the Gemini API key and connection "
            "if you expected a Gemini response."
        )

    approval = models.Approval(
        action_type="CREATE_REPAIR",
        payload=json.dumps(payload),
        status="PENDING_APPROVAL",
    )
    db.add(approval)
    db.add(
        models.AuditLog(
            actor="AI Agent",
            action=f"Prepared {agent_mode} workflow and requested approval",
        )
    )
    db.commit()
    db.refresh(approval)

    return {
        "success": True,
        "agent_mode": agent_mode,
        "message": message,
        "plan": payload,
        "approval_id": approval.id,
    }


def approve_action(db, aid, decision):
    approval = db.query(models.Approval).filter_by(id=aid).first()
    if not approval:
        return None

    if approval.status != "PENDING_APPROVAL":
        return {"error": "Approval already processed"}

    if decision not in ("approve", "reject"):
        return {"error": "Decision must be approve or reject"}

    if decision == "reject":
        approval.status = "REJECTED"
        db.add(
            models.AuditLog(
                actor="Technician",
                action=f"Rejected proposal {aid}",
            )
        )
        db.commit()
        return {"success": True, "status": approval.status}

    payload = json.loads(approval.payload)
    customer = (
        db.query(models.Customer)
        .filter_by(phone=payload["customer_phone"])
        .first()
    )

    if not customer:
        customer = models.Customer(
            name=payload["customer_name"],
            phone=payload["customer_phone"],
        )
        db.add(customer)
        db.flush()

    repair = models.Repair(
        customer_id=customer.id,
        device=payload["device"],
        issue=payload["issue"],
        status="RECEIVED",
    )
    db.add(repair)
    approval.status = "APPROVED"
    db.add(
        models.AuditLog(
            actor="Technician",
            action=f"Approved proposal {aid} and created repair",
        )
    )
    db.commit()
    db.refresh(repair)

    return {
        "success": True,
        "status": "APPROVED",
        "repair_id": repair.id,
        "job_id": f"KOS-{repair.id:05d}",
    }
