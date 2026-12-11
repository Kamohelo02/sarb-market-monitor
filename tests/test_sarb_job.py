from unittest.mock import MagicMock

from sarb_market_monitor.config import Settings
from sarb_market_monitor.ingestion import sarb_job


def test_run_lands_files_in_bronze(tmp_path):
    settings = Settings("local", "INFO", "https://x.test", 5, tmp_path, None)
    client = MagicMock()
    client.home_page_rates.return_value = {"cpi": 1}
    client.fx_daily_history.return_value = [{"usd": 17}]
    paths = sarb_job.run(settings=settings, client=client)
    assert len(paths) == 2
    assert all(p.exists() for p in paths)
