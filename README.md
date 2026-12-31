# BEV Advanced — Automotive Vision

A Python desktop prototype for transforming a road-camera view into a Bird's-Eye View (BEV) using a planar homography.

## Current features
- Open prerecorded video
- Connect to a USB camera (camera index 0)
- Select four road-plane points in the order TL, TR, BR, BL
- Display original and BEV views side by side
- Save calibration metadata as JSON

## Setup (Windows)
```powershell
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## Calibration
1. Open a video or connect a camera.
2. Click **Select 4 Points**.
3. Click four points on the approximately planar road surface in this order:
   top-left, top-right, bottom-right, bottom-left.
4. Save the calibration if desired.

## Important limitation
This prototype uses a single homography and assumes the selected region is approximately planar. It does not produce a metrically accurate 3D reconstruction. Elevated objects can appear distorted in BEV.

## Roadmap
- Metric calibration and camera intrinsics
- Lane detection
- Quantitative evaluation
- Improved live-camera processing
- Exportable experiment reports
