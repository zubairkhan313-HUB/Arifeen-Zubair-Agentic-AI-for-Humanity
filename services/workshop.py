from database import models

def create_customer(db, payload):
    item = models.Customer(**payload.model_dump())
    db.add(item); db.add(models.AuditLog(actor="Technician", action=f"Created customer {payload.name}"))
    db.commit(); db.refresh(item); return item

def create_repair(db, payload):
    item = models.Repair(**payload.model_dump())
    db.add(item); db.add(models.AuditLog(actor="Technician", action=f"Created repair for {payload.device}"))
    db.commit(); db.refresh(item); return item

def create_inventory_item(db, payload):
    item = models.InventoryItem(**payload.model_dump())
    db.add(item); db.add(models.AuditLog(actor="Technician", action=f"Added inventory item {payload.name}"))
    db.commit(); db.refresh(item); return item

def build_dashboard(db):
    return {
        "customers": db.query(models.Customer).count(),
        "total_repairs": db.query(models.Repair).count(),
        "active_repairs": db.query(models.Repair).filter(models.Repair.status.notin_(["COMPLETED", "CANCELLED"])).count(),
        "completed_repairs": db.query(models.Repair).filter_by(status="COMPLETED").count(),
        "inventory_items": db.query(models.InventoryItem).count(),
        "low_stock": db.query(models.InventoryItem).filter(models.InventoryItem.quantity <= models.InventoryItem.min_stock).count()
    }
