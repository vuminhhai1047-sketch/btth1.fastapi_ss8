from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field
from typing import Optional, Literal

app = FastAPI()

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hàng Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hàng Tiết Kiệm", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

class CarrierSchema(BaseModel):
    code: str = Field(..., min_length=1, description="Mã đối tác duy nhất")
    name: str = Field(..., min_length=3, description="Tên đối tác tối thiểu 3 ký tự")
    max_weight_capacity: int = Field(..., gt=0, description="Tải trọng phải lớn hơn 0")
    status: Literal["ACTIVE", "INACTIVE", "SUSPENDED"]

class ShipmentCreate(BaseModel):
    carrier_id: int
    order_reference: str = Field(..., min_length=1)
    total_weight: int = Field(..., gt=0, description="Khối lượng phải lớn hơn 0")
    dispatch_date: str
    shift: Literal["MORNING", "AFTERNOON", "NIGHT"]

@app.get("/carriers")
def get_carriers(
    keyword: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    min_weight: Optional[int] = Query(None, alias="min_weight")
):
    results = carriers
    if keyword:
        k = keyword.lower()
        results = [c for c in results if k in c["code"].lower() or k in c["name"].lower()]
    if status:
        results = [c for c in results if c["status"] == status]
    if min_weight:
        results = [c for c in results if c["max_weight_capacity"] >= min_weight]
    return results

@app.post("/carriers", status_code=201)
def create_carrier(carrier_in: CarrierSchema):
    if any(c["code"] == carrier_in.code for c in carriers):
        raise HTTPException(status_code=400, detail="Mã nhà vận chuyển đã tồn tại trên hệ thống")
    
    new_id = max([c["id"] for c in carriers], default=0) + 1
    new_carrier = {"id": new_id, **carrier_in.dict()}
    carriers.append(new_carrier)
    return new_carrier

@app.get("/carriers/{carrier_id}")
def get_carrier(carrier_id: int):
    carrier = next((c for c in carriers if c["id"] == carrier_id), None)
    if not carrier:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhà vận chuyển")
    return carrier

@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int, carrier_in: CarrierSchema):
    carrier = next((c for c in carriers if c["id"] == carrier_id), None)
    if not carrier:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhà vận chuyển")
    
    if any(c["code"] == carrier_in.code and c["id"] != carrier_id for c in carriers):
        raise HTTPException(status_code=400, detail="Mã nhà vận chuyển đã tồn tại trên hệ thống")
        
    carrier.update(carrier_in.dict())
    return carrier

@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    global carriers
    carrier = next((c for c in carriers if c["id"] == carrier_id), None)
    if not carrier:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhà vận chuyển")
    carriers = [c for c in carriers if c["id"] != carrier_id]
    return {"message": "Xóa nhà vận chuyển thành công"}

@app.get("/shipments")
def get_all_shipments():
    return shipments

@app.post("/shipments", status_code=201)
def create_shipment(shipment_in: ShipmentCreate):
    carrier = next((c for c in carriers if c["id"] == shipment_in.carrier_id), None)
    if not carrier:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhà vận chuyển")

    if carrier["status"] != "ACTIVE":
        raise HTTPException(
            status_code=400, 
            detail=f"Nhà vận chuyển đang không hoạt động (Trạng thái: {carrier['status']})"
        )

    if shipment_in.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(
            status_code=400, 
            detail=f"Khối lượng vượt quá tải trọng của nhà vận chuyển ({carrier['max_weight_capacity']})"
        )

    is_conflicted = any(
        s for s in shipments 
        if s["carrier_id"] == shipment_in.carrier_id 
        and s["dispatch_date"] == shipment_in.dispatch_date 
        and s["shift"] == shipment_in.shift
    )
    if is_conflicted:
        raise HTTPException(
            status_code=400, 
            detail="Nhà vận chuyển đã có lịch giao hàng vào ngày và ca làm việc này"
        )
        
    new_id = max([s["id"] for s in shipments], default=0) + 1
    new_shipment = {"id": new_id, **shipment_in.dict()}
    shipments.append(new_shipment)
    
    return new_shipment