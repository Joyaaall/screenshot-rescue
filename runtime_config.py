"""Conservative shared defaults for laptop and 2-core ARM server."""
import os

def positive_int(name,default,maximum):
    raw=os.environ.get(name,str(default))
    try:value=int(raw)
    except ValueError:raise ValueError(f'{name} must be an integer') from None
    if not 1<=value<=maximum:raise ValueError(f'{name} must be between 1 and {maximum}')
    return value

CPU_THREADS=positive_int('RESCUE_CPU_THREADS',2,2)
_raw=os.environ.get('RESCUE_SEMANTIC','1')
if _raw not in ('0','1'):raise ValueError('RESCUE_SEMANTIC must be 0 or 1')
SEMANTIC_ENABLED=_raw=='1'
# Apply before importing NumPy, ONNX Runtime, or PyTorch.
for key in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]=str(CPU_THREADS)
os.environ['TOKENIZERS_PARALLELISM']='false'
