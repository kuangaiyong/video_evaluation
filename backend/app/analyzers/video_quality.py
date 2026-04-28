import cv2
import numpy as np

from app.analyzers.rule_engine import RuleMetric


def evaluate_frame_quality(frame: np.ndarray) -> list[RuleMetric]:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    mean_luma = float(gray.mean())
    dark_ratio = float((gray < 15).mean())
    bright_ratio = float((gray > 240).mean())
    laplacian_variance = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    return [
        RuleMetric(
            check_item="black_frame",
            actual_value={"mean_luma": mean_luma, "dark_ratio": dark_ratio},
            threshold_value={"max_mean_luma": 15, "min_dark_ratio": 0.95},
            passed=not (mean_luma < 15 and dark_ratio > 0.95),
            failed_reason="Frame is close to full black." if mean_luma < 15 and dark_ratio > 0.95 else None,
        ),
        RuleMetric(
            check_item="white_frame",
            actual_value={"mean_luma": mean_luma, "bright_ratio": bright_ratio},
            threshold_value={"min_mean_luma": 240, "min_bright_ratio": 0.95},
            passed=not (mean_luma > 240 and bright_ratio > 0.95),
            failed_reason="Frame is close to full white." if mean_luma > 240 and bright_ratio > 0.95 else None,
        ),
        RuleMetric(
            check_item="blur",
            actual_value={"laplacian_variance": laplacian_variance},
            threshold_value={"min_laplacian_variance": 80},
            passed=laplacian_variance >= 80,
            failed_reason="Frame appears blurry." if laplacian_variance < 80 else None,
        ),
    ]
