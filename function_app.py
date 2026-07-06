import logging
import azure.functions as func

app = func.FunctionApp()

@app.timer_trigger(
    schedule="0 */5 * * * *",
    arg_name="mytimer",
    run_on_startup=False,
    use_monitor=True,
)
def opensky_timer(mytimer: func.TimerRequest) -> None:
    logging.warning("AAAAA TIMER ENTERED")

    if mytimer.past_due:
        logging.warning("AAAAA TIMER IS PAST DUE")

    try:
        logging.warning("AAAAA ABOUT TO IMPORT main()")
        from src.flight_tracker.main import main

        logging.warning("AAAAA ABOUT TO CALL main()")
        main()
        logging.warning("AAAAA main() FINISHED SUCCESSFULLY")

    except Exception:
        logging.exception("AAAAA TIMER FAILED WITH REAL EXCEPTION")
        raise