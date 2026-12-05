from app import state

from typing import Annotated

from fastapi import APIRouter, Query, status
from fastapi import Depends

from app.deps import TestManagementServiceDep
from app.deps import VitalSignsManagementServiceDep
from app.services.monitored_vital_sign import MonitoredVitalSign

from sqlalchemy.orm import Session
from app.db import get_db

router = APIRouter(prefix="/api", tags=["vital signs"])

#DBSession = Annotated[Session, Depends(get_db)]

@router.post("/create_vital_sign")
def create_vital_signs(service: TestManagementServiceDep):
    #service.create_vital_sign()
    return "tested"

@router.post("/create_captured_vital_sign")
def create_captured_vital_sign(service: VitalSignsManagementServiceDep):
    service.create_captured_vital_sign()
    return "created"

@router.get("/get_mon_list")
def get_mon_list():
    return state.monitored_vital_sign_list 

@router.post("/add_mon")
def add_mon():
    m = MonitoredVitalSign()
    state.monitored_vital_sign_list.append(m)

@router.get("/buffers")
def get_all_buffers():
    L = []
    for m in state.monitored_vital_sign_list:
        L.append(m.get_buffers())
    return L

