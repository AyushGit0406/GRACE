import os
import re
from dataclasses import dataclass

import pandas as pd

from app.models.document import Document


TABULAR_EXTENSIONS = {".csv", ".xls", ".xlsx"}
AGGREGATION_KEYWORDS = {
    "total": "sum",
    "sum": "sum",
    "average": "mean",
    "avg": "mean",
    "mean": "mean",
    "minimum": "min",
    "min": "min",
    "maximum": "max",
    "max": "max",
    "count": "count",
}


@dataclass
class TabularResult:
    answer: str
    source: str


def answer_tabular_question(question: str, documents: list[Document]) -> list[str]:
    """
    Answer common CSV/Excel questions with pandas instead of asking the LLM
    to guess from flattened table text.
    """
    results = []
    for document in documents:
        ext = os.path.splitext(document.filename)[1].lower()
        if ext not in TABULAR_EXTENSIONS:
            continue

        try:
            df = _load_dataframe(document.file_path, ext)
        except Exception as e:
            results.append(f"[{document.filename}] Could not read table: {e}")
            continue

        result = _answer_with_dataframe(question, df, document.filename)
        if result:
            results.append(result.answer)

    return results


def _load_dataframe(file_path: str, ext: str) -> pd.DataFrame:
    if ext == ".csv":
        df = pd.read_csv(file_path)
    else:
        df = pd.read_excel(file_path)
    return df.dropna(how="all")


def _answer_with_dataframe(
    question: str,
    df: pd.DataFrame,
    filename: str,
) -> TabularResult | None:
    if df.empty:
        return None

    q = question.lower()
    numeric_columns = [
        col for col in df.columns if pd.api.types.is_numeric_dtype(df[col])
    ]
    if not numeric_columns:
        return None

    if _asks_percentage_change(q):
        return _percentage_change(q, df, filename, numeric_columns)

    operation = _detect_operation(q)
    if not operation:
        return None

    column = _best_column_match(q, df.columns, numeric_columns)
    if not column:
        return None

    series = pd.to_numeric(df[column], errors="coerce").dropna()
    if series.empty:
        return None

    if operation == "sum":
        value = series.sum()
    elif operation == "mean":
        value = series.mean()
    elif operation == "min":
        value = series.min()
    elif operation == "max":
        value = series.max()
    elif operation == "count":
        value = series.count()
    else:
        return None

    return TabularResult(
        answer=(
            f"[{filename}] {operation} of '{column}' = {_format_number(value)} "
            f"(computed from {len(series)} numeric rows)."
        ),
        source=filename,
    )


def _detect_operation(question: str) -> str | None:
    for keyword, operation in AGGREGATION_KEYWORDS.items():
        if re.search(rf"\b{re.escape(keyword)}\b", question):
            return operation
    if "how many" in question:
        return "count"
    return None


def _asks_percentage_change(question: str) -> bool:
    return (
        "percentage" in question
        and ("increase" in question or "decrease" in question or "change" in question)
    )


def _percentage_change(
    question: str,
    df: pd.DataFrame,
    filename: str,
    numeric_columns: list[str],
) -> TabularResult | None:
    column = _best_column_match(question, df.columns, numeric_columns)
    if not column:
        return None

    series = pd.to_numeric(df[column], errors="coerce").dropna()
    if len(series) < 2:
        return None

    first = series.iloc[0]
    second = series.iloc[1]
    if first == 0:
        return TabularResult(
            answer=f"[{filename}] Percentage change for '{column}' cannot be computed because the first value is 0.",
            source=filename,
        )

    change = ((second - first) / first) * 100
    direction = "increase" if change >= 0 else "decrease"
    return TabularResult(
        answer=(
            f"[{filename}] '{column}' changed from {_format_number(first)} to "
            f"{_format_number(second)}, a {abs(change):.2f}% {direction}."
        ),
        source=filename,
    )


def _best_column_match(
    question: str,
    columns,
    fallback_columns: list[str],
) -> str | None:
    normalized_question = _normalize(question)
    best_col = None
    best_score = 0

    for column in columns:
        normalized_column = _normalize(str(column))
        column_tokens = set(normalized_column.split())
        if not column_tokens:
            continue

        score = sum(1 for token in column_tokens if token in normalized_question)
        if normalized_column in normalized_question:
            score += 3

        if score > best_score:
            best_score = score
            best_col = column

    if best_col is not None and best_score > 0:
        return best_col

    return fallback_columns[0] if len(fallback_columns) == 1 else None


def _normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def _format_number(value) -> str:
    if pd.isna(value):
        return "N/A"
    if float(value).is_integer():
        return f"{int(value):,}"
    return f"{float(value):,.2f}"
