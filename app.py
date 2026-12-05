from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from database.session import Base, engine, get_db
from database import models
from pydantic import BaseModel, Field
from agent.orchestrator import process_complaint, approve_action

Base.metadata.create_all(bind=engine)
app = FastAPI(title="KAARIGAR OS", version="1.0.0")
PROJECT_DIR = Path(__file__).resolve().parent
STATIC_DIR = PROJECT_DIR / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

class CustomerIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=7, max_length=25)
class RepairIn(BaseModel):
    customer_id: int
    device: str
    issue: str
class InventoryIn(BaseModel):
    name: str
    sku: str
    quantity: int = Field(ge=0)
    min_stock: int = Field(default=2, ge=0)
    unit_price: float = Field(ge=0)
class AgentIn(BaseModel):
    complaint: str = Field(min_length=5, max_length=2000)
    customer_name: str = "Walk-in Customer"
    customer_phone: str = "Not provided"
    device: str = "Unknown device"
class DecisionIn(BaseModel):
    decision: str

@app.get("/")
def home(): return FileResponse(STATIC_DIR / "index.html")
@app.get("/api/health")
def health(): return {"status":"healthy"}
@app.get("/api/dashboard")
def dashboard(db: Session=Depends(get_db)):
    return {"customers":db.query(models.Customer).count(),
            "repairs":db.query(models.Repair).count(),
            "active":db.query(models.Repair).filter(models.Repair.status.notin_(["COMPLETED","CANCELLED"])).count(),
            "inventory":db.query(models.InventoryItem).count(),
            "low_stock":db.query(models.InventoryItem).filter(models.InventoryItem.quantity<=models.InventoryItem.min_stock).count()}
@app.get("/api/customers")
def customers(db: Session=Depends(get_db)): return db.query(models.Customer).all()
@app.post("/api/customers")
def add_customer(x:CustomerIn,db:Session=Depends(get_db)):
    obj=models.Customer(**x.model_dump()); db.add(obj); db.commit(); db.refresh(obj); return obj
@app.get("/api/repairs")
def repairs(db:Session=Depends(get_db)): return db.query(models.Repair).order_by(models.Repair.id.desc()).all()
@app.post("/api/repairs")
def add_repair(x:RepairIn,db:Session=Depends(get_db)):
    if not db.query(models.Customer).filter_by(id=x.customer_id).first(): raise HTTPException(404,"Customer not found")
    obj=models.Repair(**x.model_dump()); db.add(obj); db.commit(); db.refresh(obj); return obj
@app.patch("/api/repairs/{rid}/status")
def status(rid:int,status:str,db:Session=Depends(get_db)):
    allowed={"RECEIVED","DIAGNOSIS","IN_PROGRESS","WAITING_PARTS","COMPLETED","CANCELLED"}
    if status not in allowed: raise HTTPException(400,"Invalid status")
    obj=db.query(models.Repair).filter_by(id=rid).first()
    if not obj: raise HTTPException(404,"Repair not found")
    obj.status=status; db.add(models.AuditLog(actor="Technician",action=f"Repair {rid}: {status}")); db.commit(); return obj
@app.get("/api/inventory")
def inventory(db:Session=Depends(get_db)): return db.query(models.InventoryItem).all()
@app.post("/api/inventory")
def add_inventory(x:InventoryIn,db:Session=Depends(get_db)):
    obj=models.InventoryItem(**x.model_dump()); db.add(obj); db.commit(); db.refresh(obj); return obj
@app.post("/api/agent/chat")
def agent_chat(x:AgentIn,db:Session=Depends(get_db)): return process_complaint(db,x)
@app.get("/api/agent/approvals")
def approvals(db:Session=Depends(get_db)): return db.query(models.Approval).order_by(models.Approval.id.desc()).all()
@app.post("/api/agent/approvals/{aid}")
def decide(aid:int,x:DecisionIn,db:Session=Depends(get_db)):
    result=approve_action(db,aid,x.decision)
    if result is None: raise HTTPException(404,"Approval not found")
    if result.get("error"): raise HTTPException(400,result["error"])
    return result
@app.get("/api/audit")
def audit(db:Session=Depends(get_db)): return db.query(models.AuditLog).order_by(models.AuditLog.id.desc()).all()
@app.post("/api/demo/seed")
def seed(db:Session=Depends(get_db)):
    if db.query(models.Customer).count()==0:
        c=models.Customer(name="Ayesha Khan",phone="03001234567"); db.add(c); db.flush()
        db.add_all([models.InventoryItem(name="Samsung A52 Display",sku="SAM-A52-DIS",quantity=4,min_stock=2,unit_price=4500),
                    models.InventoryItem(name="iPhone 13 Charging Flex",sku="IPH13-FLEX",quantity=2,min_stock=2,unit_price=3200),
                    models.Repair(customer_id=c.id,device="Samsung A52",issue="Black screen; phone vibrates",status="RECEIVED")])
        db.add(models.AuditLog(actor="System",action="Demo data initialized")); db.commit()
    return {"success":True,"message":"Demo data loaded"}
