import sys
from pathlib import Path
import logging
import azure.functions as func

sys.path.append(str(Path(__file__).parent / "src"))

from flight_tracker.main import main
app = func.FunctionApp()

@app.timer_trigger(
    schedule="0 */5 * * * *",
    arg_name="timer",
    run_on_startup=False
)
def opensky_timer(timer: func.TimerRequest) -> None:
    logging.info("OpenSky timer started")
    main()
    logging.info("OpenSky timer finished")