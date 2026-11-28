import threading
import time
from flagsmith import Flagsmith
from flagsmith.exceptions import FlagsmithAPIError, FlagsmithClientError
from urllib3.util.retry import Retry
from core import convert, on_time

PROFILES = ("healthy","document-unavailable","degraded-recovery")


class EpisodeSDK(Flagsmith):
    """Scoped transport injection around the pinned SDK; evaluation is upstream code."""
    def __init__(self, profile, key, base):
        self.profile = profile
        self.started = time.monotonic()
        self.attempts = self.transmitted = self.documents = 0
        self.ready = threading.Event()
        super().__init__(environment_key=key,api_url=base,enable_local_evaluation=True,
            environment_refresh_interval_seconds=0.1,request_timeout_seconds=0.8,retries=Retry(total=0))

    def update_environment(self):
        super().update_environment()
        if self._local_evaluation is not None:
            self.ready.set()

    def _get_json_response(self, url, method, body=None):
        identity = url == self.identities_url
        document = url == self.environment_url
        if document:
            self.documents += 1
        if identity:
            self.attempts += 1
        recovering = self.profile=="degraded-recovery" and time.monotonic()-self.started<0.2
        if recovering or (document and self.profile=="document-unavailable"):
            raise FlagsmithAPIError("Controlled local fixture: dependency unavailable")
        if identity:
            self.transmitted += 1
        return super()._get_json_response(url,method,body)

    def finish(self):
        self.close()
        self.environment_data_polling_manager_thread.join()
        self.session.close()


def run(fifo, arm, profile, key, base, deadline):
    sdk = EpisodeSDK(profile,key,base)
    result = []
    try:
        if arm=="B":
            sdk.ready.wait(max(0,min(.3,deadline-time.monotonic())))
        while not fifo.empty() and on_time(time.monotonic(),deadline):
            row = fifo.get_nowait()
            try:
                flags = sdk.get_identity_flags(row[0], transient=True)
                rule = flags.get_flag("import_format")
                if not rule.enabled:
                    break
                result.append(convert(row,rule.value))
            except (FlagsmithClientError,ValueError):
                break
        return result,sdk.attempts,sdk.transmitted,sdk.documents
    finally:
        sdk.finish()
