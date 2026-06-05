import pandas as pd
import logging
import os

def setup_logging(log_file):
    logging.basicConfig(
        filename=log_file,
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        encoding='utf-8'
    )

def save_results(results, output_csv):
    if not results:
        return
    df = pd.DataFrame(results)
    cols = ['filename', 'ASL', 'AWLS', 'TTR', 'H', 'ИПКН', 'zone']
    df = df[cols]
    df.to_csv(output_csv, index=False, encoding='utf-8-sig')