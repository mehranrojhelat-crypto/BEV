import cv2
import numpy as np

class IPMTransformer:
    """Perspective-to-BEV transform for an approximately planar road surface."""
    def __init__(self, output_size=(640, 360), road_width_fraction=0.60):
        self.output_size = tuple(output_size)  # (width, height)
        self.road_width_fraction = float(road_width_fraction)
        self.source_points = None
        self.matrix = None

    def set_points(self, points):
        points = np.asarray(points, dtype=np.float32)
        if points.shape != (4, 2):
            raise ValueError("Exactly four 2D points are required.")

        # Expected order: top-left, top-right, bottom-right, bottom-left.
        if not self._valid_quad(points):
            raise ValueError("Points must form a non-degenerate quadrilateral in TL, TR, BR, BL order.")

        width, height = self.output_size
        margin = (1.0 - self.road_width_fraction) * width / 2.0
        dst = np.float32([
            [margin, 0],
            [width - 1 - margin, 0],
            [width - 1 - margin, height - 1],
            [margin, height - 1]
        ])
        self.matrix = cv2.getPerspectiveTransform(points, dst)
        self.source_points = points
        return self.matrix

    @staticmethod
    def _valid_quad(p):
        # Reject duplicate points and near-zero-area quadrilaterals.
        if len(np.unique(p, axis=0)) != 4:
            return False
        area = abs(cv2.contourArea(p.reshape(-1, 1, 2)))
        return area > 100.0

    def transform(self, frame):
        if self.matrix is None:
            return None
        w, h = self.output_size
        return cv2.warpPerspective(frame, self.matrix, (w, h),
                                   flags=cv2.INTER_LINEAR,
                                   borderMode=cv2.BORDER_CONSTANT)

    def clear(self):
        self.source_points = None
        self.matrix = None
