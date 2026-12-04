"""Home page catalog."""
from fastapi import APIRouter
from kmrd_reader import get_catalog

router = APIRouter()

@router.get('/api/catalog/home')
def catalog_home():
    return get_catalog().home()
