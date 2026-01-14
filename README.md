# Todo Automation System

This project contains a complete system for a Todo List that can be:
1. Managed via Mobile App.
2. Printed to Paper.
3. Automatically updated by scanning the paper with the App (using Camera).

## Components

1. **Backend (Django)**: Handles data, generates PDFs, and processes scanned images.
2. **Mobile App (Flutter)**: UI for managing tasks and using the camera.

## Setup Instructions

### Backend

1. Navigate to `backend/`.
2. Create and activate virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run migrations and server:
   ```bash
   python3 manage.py migrate
   python3 manage.py runserver 0.0.0.0:8000
   ```
   *Note: Ensure your machine's firewall allows connections on port 8000.*

### Sensor App (Native Android)

1. Navigate to `mobile_app/android_sensor_app/`.
2. Open this folder in **Android Studio**.
3. Allow Gradle to sync and build the project.
4. Run on your Android Device/Emulator.
   - Note: The app requires Camera permissions.
5. Enter your Backend IP and Click **Start Sensor**.
   - It will take a photo every 5 seconds and upload it to the backend.

### Main App (Todo Scanner)

1. Navigate to `mobile_app/todo_scanner/`.
2. Install dependencies:
   ```bash
   flutter pub get
   ```
3. Update API Config:
   - Edit `lib/api_service.dart`.
   - Update `baseUrl` to match your backend IP.
     - Android Emulator: `http://10.0.2.2:8000/api`
     - iOS Simulator / Real Device: `http://<YOUR_LOCAL_IP>:8000/api`
4. Run the app:
   ```bash
   flutter run
   ```

## Usage Flow

1. **Create Tasks**: Add tasks using the App.
2. **Print**: Click the Print/PDF icon in the App. Save or Print the PDF.
3. **Work**: Tick the boxes on the paper physically with a pen.
4. **Scan**: Click the Camera icon in the App. Take a photo of the paper.
   - Ensure the 4 corner markers are visible.
5. **Update**: The App will upload the image, the Backend will analyze it, and your tasks will be updated!

## Technical Details

- **Computer Vision**: The backend uses OpenCV to detect the 4 corner markers, correct the perspective (warp), and check the checkbox regions for dark marks.
- **PDF Generation**: ReportLab is used to generate the PDF with precise coordinates.
