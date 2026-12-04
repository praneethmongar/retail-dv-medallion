.PHONY: setup data sql run gold export test demo all
setup:
	python3 -m pip install -r requirements.txt
data:
	python3 scripts/generate_sample_data.py
sql:
	python3 scripts/generate_sql.py
run:
	python3 scripts/run_pipeline.py --reset --all
gold:
	python3 gold/build_gold.py
export:
	python3 scripts/export_for_forecasting.py
test:
	python3 -m pytest tests/ -v
demo:
	python3 scripts/build_demo_db.py
all: data sql run gold export test demo
