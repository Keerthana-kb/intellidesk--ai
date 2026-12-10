
import os
import pandas as pd

# Base directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

RAW_DIR = os.path.join(BASE_DIR, "dataset", "raw")
PROCESSED_DIR = os.path.join(BASE_DIR, "dataset", "processed")

os.makedirs(PROCESSED_DIR, exist_ok=True)


def prepare_data(split):
    # Load ticket descriptions
    tickets = pd.read_csv(
        os.path.join(RAW_DIR, f"X_{split}.csv")
    )

    # Load category labels
    labels = pd.read_csv(
        os.path.join(RAW_DIR, f"y_{split}.csv")
    )

    # Match tickets and labels using ticket ID
    merged = pd.merge(
        tickets,
        labels,
        on="id",
        how="inner",
        validate="one_to_one"
    )

    # Check missing values
    if merged["text"].isna().any():
        raise ValueError(f"Missing ticket descriptions in {split}")

    if merged["category_truth"].isna().any():
        raise ValueError(f"Missing category labels in {split}")

    # Rename columns for clarity
    merged = merged.rename(columns={
        "text": "description",
        "category_truth": "category"
    })

    # Keep required columns
    merged = merged[["id", "description", "category"]]

    # Save processed dataset
    output_path = os.path.join(
        PROCESSED_DIR,
        f"{split}_processed.csv"
    )

    merged.to_csv(output_path, index=False)

    print(f"\n{split.upper()} dataset prepared")
    print(f"Records: {len(merged)}")
    print(f"Saved: {output_path}")

    print("\nCategory distribution:")
    print(merged["category"].value_counts())


def main():
    prepare_data("train")
    prepare_data("test")

    print("\nDataset preparation completed successfully!")


if __name__ == "__main__":
    main()
