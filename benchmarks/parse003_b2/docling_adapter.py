"""Independent local Docling end-to-end extraction, not fixed OCR."""
import os,json,time,resource,argparse
from pathlib import Path
os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1';os.environ['OMP_NUM_THREADS']='4'
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions,TesseractCliOcrOptions,TableFormerMode
from docling.datamodel.accelerator_options import AcceleratorOptions,AcceleratorDevice
from docling.document_converter import DocumentConverter,PdfFormatOption
HERE=Path(__file__).resolve().parent;LOCAL=HERE/'local'
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--only',type=int);a=ap.parse_args()
    opts=PdfPipelineOptions(artifacts_path=LOCAL/'docling-models',do_ocr=True,do_table_structure=True,enable_remote_services=False,accelerator_options=AcceleratorOptions(num_threads=4,device=AcceleratorDevice.CPU))
    opts.ocr_options=TesseractCliOcrOptions(lang=['eng'],force_full_page_ocr=True,psm=3)
    opts.table_structure_options.mode=TableFormerMode.ACCURATE
    opts.table_structure_options.do_cell_matching=True
    t=time.perf_counter();converter=DocumentConverter(format_options={InputFormat.PDF:PdfFormatOption(pipeline_options=opts)})
    converter.initialize_pipeline(InputFormat.PDF);init=time.perf_counter()-t
    print('init',init,flush=True)
    manifest=json.loads((LOCAL/'input_manifest.json').read_text())
    pages=sorted({m['page'] for m in manifest if m['document']=='development'})
    if a.only:pages=[a.only]
    pdf=Path.home()/'Downloads/RESEARCH_PAPERS/AGARWAL-MandatoryPortfolioDisclosure-2015.pdf'
    out=LOCAL/'docling';out.mkdir(exist_ok=True)
    for p in pages:
        f=out/f'p{p}.json'
        if f.exists():continue
        start=time.perf_counter();err=''
        try:
            result=converter.convert(pdf,page_range=(p,p),raises_on_error=False)
            doc=result.document.export_to_dict();status=str(result.status);errors=[str(e)[:250] for e in result.errors]
        except Exception as exc:doc={};status='error';errors=[];err=f'{type(exc).__name__}: {str(exc)[:250]}'
        row=dict(page=p,document=doc,status=status,errors=errors,error=err,seconds=time.perf_counter()-start,init_seconds=init,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20)
        f.write_text(json.dumps(row,ensure_ascii=False));print(p,status,len(doc.get('tables',[])),round(row['seconds'],2),err,flush=True)
if __name__=='__main__':main()
