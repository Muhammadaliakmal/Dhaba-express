import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.StreamHandler(),
              logging.FileHandler("app.log")],
)
logger = logging.getLogger(__name__)

logger.info("Order %s received", 101)
try:
    fee = 500 / 0
except ZeroDivisionError:
    logger.exception("Order %s failed", 101)
