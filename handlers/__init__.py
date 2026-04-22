from .start import router as start_router
from .habits import router as habits_router
from .rating import router as rating_router
from .friends import router as friends_router
from .my_quits import router as my_quits_router
from .sos import router as sos_router

routers = [start_router, habits_router, rating_router, friends_router, my_quits_router, sos_router]
