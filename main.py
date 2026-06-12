import logging
import sys
from logging import INFO

import uvicorn
from fastapi import FastAPI

log_format = "[%(asctime)s]::[%(levelname)s]::%(module)s::%(lineno)d::%(message)s"
logging.basicConfig(format=log_format, level=INFO, stream=sys.stdout)

app = FastAPI()

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8080, log_config=None)
