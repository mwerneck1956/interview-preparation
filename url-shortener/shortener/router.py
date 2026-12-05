from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse

from shortener.dependencies import ShortenerServiceDep
from shortener.schemas import CreateLinkRequest, Link

router = APIRouter(tags=["shortener"])


@router.post("/short", status_code=201)
async def short_url(link: CreateLinkRequest, service: ShortenerServiceDep) -> Link:
    return await service.create_link(link.original_url)


@router.get("/get_original_url/{short_code}", status_code=302)
async def get_original_url(
    short_code: str, service: ShortenerServiceDep
) -> RedirectResponse:
    original_url = await service.get_original_url(short_code)
    if original_url is None:
        raise HTTPException(status_code=404, detail="Link não encontrado.")
    return RedirectResponse(url=original_url, status_code=302)
