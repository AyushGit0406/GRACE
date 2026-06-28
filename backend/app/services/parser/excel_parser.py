import pandas as pd

def parse_excel(file_path: str) -> tuple[str, pd.DataFrame]:
    df = pd.read_excel(file_path)
    df = df.dropna(how="all")
    text = df.to_string(index=False)
    return text, df