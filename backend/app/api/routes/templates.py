"""Template catalog routes."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.models import Template
from app.services.template_catalog import TEMPLATES_CATALOG, seed_templates

router = APIRouter(prefix="/templates", tags=["Templates"])


@router.get("")
async def list_templates(db: AsyncSession = Depends(get_db)) -> list[dict]:
    rows = (await db.execute(select(Template).order_by(Template.sort_order.asc()))).scalars().all()
    if not rows:
        await seed_templates(db)
        return TEMPLATES_CATALOG
    return [
        {
            "id": row.id,
            "name": row.name,
            "description": row.description,
            "default_layout": row.default_layout,
            "preview_config": row.preview_config,
            "is_premium": row.is_premium,
            "sort_order": row.sort_order,
        }
        for row in rows
    ]
