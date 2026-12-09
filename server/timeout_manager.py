from threading import Thread


def start_timeout(store, interval, stop_event):
    def run():
        while not stop_event.wait(interval):
            store.expire()
    thread = Thread(target=run, name="timeout", daemon=True)
    thread.start()
    return thread
