"""Divo: pemodelan dekarbonisasi industri dengan optimasi biaya atau accounting."""
import os

# numpy memesan sekitar 675 MB per proses untuk hitungan paralel. Sistem persamaan di sini kecil dan tidak memerlukannya.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from .model import (PURCHASE, REST, BuildLimit, DataError, EmissionLimit, Flow, Mix, MixLimit, Project, Retrofit,
                    RetrofitLimit, ShareLimit, State, StockLimit, Supplier, SupplyLimit, Technology, at, validate)
from .run import Plan, Result, account, copy_to_plan, optimize
from .book import BASE, Book
from .examples import cement_book, steel_book
from .store import calculate, open_project, save_project

__version__ = "1.2.1.dev1"
TRIAL = "dev" in __version__            # versi uji dipasang berdampingan dengan rilis, dengan folder dan data sendiri
APP = "Divo Uji" if TRIAL else "Divo"
TAGLINE = "Industrial Decarbonization Modeling Platform"
__all__ = ["BASE", "Book", "calculate", "cement_book", "open_project", "save_project", "steel_book", "PURCHASE", "REST", "BuildLimit", "DataError", "EmissionLimit", "Flow", "Mix", "MixLimit", "Plan", "Project",
           "Result", "Retrofit", "RetrofitLimit", "ShareLimit", "State", "StockLimit", "Supplier", "SupplyLimit", "Technology",
           "account", "at", "copy_to_plan", "optimize", "validate"]
