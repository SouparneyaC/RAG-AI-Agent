"""Shared experimental cells; literal text is always retained."""
from dataclasses import dataclass,field,asdict
from typing import Literal

Status=Literal['observed','intentional_blank','missing_extraction','ambiguous_assignment','unresolved_structure']
@dataclass
class Cell:
    document_id:str
    pages:list[int]
    table:str
    title:str
    panel:str
    group:str
    row:str
    row_index:int
    column_index:int
    header_path:list[str]
    model:int|None
    raw_text:str
    coefficient:str|None
    sign:str|None
    stars:str
    statistic_type:str|None
    statistic:str|None
    bbox:list[float]
    source_boxes:list[dict]
    ocr_source:str
    method:str
    confidence:dict
    warnings:list[str]=field(default_factory=list)
    status:Status='unresolved_structure'
    def export(self):return asdict(self)
