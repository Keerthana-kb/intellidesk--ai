
import os
import joblib
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score
)

from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC


# --------------------------------
# 1. Paths
# --------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATASET_DIR = os.path.join(
    BASE_DIR, "dataset", "processed"
)

MODEL_DIR = os.path.join(BASE_DIR, "models")

os.makedirs(MODEL_DIR, exist_ok=True)


# --------------------------------
# 2. Load training and testing data
# --------------------------------

train_data = pd.read_csv(
    os.path.join(DATASET_DIR, "train_processed.csv")
)

test_data = pd.read_csv(
    os.path.join(DATASET_DIR, "test_processed.csv")
)

X_train = train_data["description"].fillna("").astype(str)
y_train = train_data["category"]

X_test = test_data["description"].fillna("").astype(str)
y_test = test_data["category"]

print("Dataset loaded successfully!")
print("Training records:", len(X_train))
print("Testing records:", len(X_test))


# --------------------------------
# 3. Define ML algorithms
# --------------------------------

models = {
    "Logistic Regression": LogisticRegression(
        max_iter=2000,
        random_state=42
    ),

    "Multinomial Naive Bayes": MultinomialNB(),

    "Linear SVM": LinearSVC(
        random_state=42
    )
}


# --------------------------------
# 4. Cross-validation
# --------------------------------

cv = StratifiedKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)

results = {}

print("\nMODEL COMPARISON")
print("=" * 50)

for model_name, classifier in models.items():

    pipeline = Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                lowercase=True,
                ngram_range=(1, 2),
                min_df=2,
                max_features=50000,
                sublinear_tf=True
            )
        ),
        ("classifier", classifier)
    ])

    scores = cross_val_score(
        pipeline,
        X_train,
        y_train,
        cv=cv,
        scoring="f1_macro",
        n_jobs=-1
    )

    mean_score = scores.mean()

    results[model_name] = {
        "pipeline": pipeline,
        "cv_f1": mean_score
    }

    print(f"\nModel: {model_name}")
    print(f"Fold scores: {scores}")
    print(f"Mean Macro F1: {mean_score:.4f}")


# --------------------------------
# 5. Select best model
# --------------------------------

best_model_name = max(
    results,
    key=lambda name: results[name]["cv_f1"]
)

best_pipeline = results[best_model_name]["pipeline"]

print("\nBEST MODEL:", best_model_name)


# --------------------------------
# 6. Train selected model
# --------------------------------

best_pipeline.fit(X_train, y_train)

print("\nBest model trained successfully!")


# --------------------------------
# 7. Evaluate on untouched test data
# --------------------------------

predictions = best_pipeline.predict(X_test)

accuracy = accuracy_score(y_test, predictions)

macro_f1 = f1_score(
    y_test,
    predictions,
    average="macro"
)

weighted_f1 = f1_score(
    y_test,
    predictions,
    average="weighted"
)

print("\nFINAL TEST RESULTS")
print("=" * 50)

print(f"Accuracy: {accuracy:.4f}")
print(f"Macro F1: {macro_f1:.4f}")
print(f"Weighted F1: {weighted_f1:.4f}")

print("\nCLASSIFICATION REPORT")

print(
    classification_report(
        y_test,
        predictions,
        zero_division=0
    )
)

print("\nCONFUSION MATRIX")

labels = sorted(y_test.unique())

print(
    pd.DataFrame(
        confusion_matrix(
            y_test,
            predictions,
            labels=labels
        ),
        index=labels,
        columns=labels
    )
)


# --------------------------------
# 8. Save trained model
# --------------------------------

model_path = os.path.join(
    MODEL_DIR,
    "ticket_classifier.joblib"
)

joblib.dump(best_pipeline, model_path)

print("\nMODEL SAVED SUCCESSFULLY!")
print("Location:", model_path)

print("\nTraining pipeline completed!")
