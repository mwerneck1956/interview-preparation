from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse

from domain.entities.link import Link
from domain.value_objects.short_code import ShortCode
from presentation.dependencies import CreateLinkUseCaseDep, GetOriginalUrlUseCaseDep
from presentation.schema import CreateLinkRequest

router = APIRouter()


@router.post("/short", status_code=201, tags=["shortener"])
async def short_url(link: CreateLinkRequest, use_case: CreateLinkUseCaseDep) -> Link:
    return await use_case.execute(link.original_url)


@router.get("/get_original_url/{short_code}", status_code=302, tags=["shortener"])
async def get_original_url(
    short_code: str, use_case: GetOriginalUrlUseCaseDep
) -> RedirectResponse:
    original_url = await use_case.execute(ShortCode(short_code))
    if original_url is not None:
        return RedirectResponse(url=original_url.model_dump(), status_code=302)
    raise HTTPException(status_code=404, detail="Link não encontrado.")
