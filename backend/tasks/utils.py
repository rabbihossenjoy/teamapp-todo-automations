import cv2
import numpy as np
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors

# Constants for layout (in points for PDF, mapped to pixels for CV)
PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN_X = 50
MARGIN_Y = 50
TITLE_Y = PAGE_HEIGHT - 100
START_Y = PAGE_HEIGHT - 150
LINE_HEIGHT = 40
CHECKBOX_SIZE = 20
MARKER_SIZE = 40  # Size of corner markers

def generate_task_pdf(tasks):
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    
    # Draw logic
    # 1. Draw 4 anchors (Corner markers)
    # Top-Left
    p.setFillColor(colors.black)
    p.rect(MARGIN_X, PAGE_HEIGHT - MARGIN_Y - MARKER_SIZE, MARKER_SIZE, MARKER_SIZE, fill=1, stroke=0)
    # Top-Right
    p.rect(PAGE_WIDTH - MARGIN_X - MARKER_SIZE, PAGE_HEIGHT - MARGIN_Y - MARKER_SIZE, MARKER_SIZE, MARKER_SIZE, fill=1, stroke=0)
    # Bottom-Left
    p.rect(MARGIN_X, MARGIN_Y, MARKER_SIZE, MARKER_SIZE, fill=1, stroke=0)
    # Bottom-Right
    p.rect(PAGE_WIDTH - MARGIN_X - MARKER_SIZE, MARGIN_Y, MARKER_SIZE, MARKER_SIZE, fill=1, stroke=0)

    # 2. Draw Title
    p.setFont("Helvetica-Bold", 24)
    p.drawString(MARGIN_X + 60, TITLE_Y, "Full Automation Todo List")

    # 3. Draw Tasks
    p.setFont("Helvetica", 14)
    y = START_Y
    
    task_coords = [] # Store logical coordinates where we expect checkboxes
    
    for i, task in enumerate(tasks):
        if y < MARGIN_Y + MARKER_SIZE + 50: # Check page bottom
            break
            
        # Draw checkbox placeholder
        # Checkbox position relative to the anchors is crucial
        # We draw a box [ ]
        # Checkbox square at (MARGIN_X + 10, y - 15)
        # origin is bottom-left
        
        # Determine check status visual
        # If already done, we might show it? Or assume this is for doing tasks.
        # Let's verify empty checkboxes for *printing* usually.
        # But if the user wants to print "current status", we can fill it.
        # For this automation, we assume we print empty boxes for 'False' tasks.
        
        cb_x = MARGIN_X + 60
        cb_y = y - 15
        
        p.setStrokeColor(colors.black)
        p.rect(cb_x, cb_y, CHECKBOX_SIZE, CHECKBOX_SIZE, fill=0, stroke=1)
        
        # Store metadata for scanner: (task_id, relative_rect)
        # We need "normalized" coordinates to check later.
        
        p.setFillColor(colors.black)
        p.drawString(cb_x + 40, y - 5, task.title)
        
        y -= LINE_HEIGHT

    p.showPage()
    p.save()
    buffer.seek(0)
    return buffer

def order_points(pts):
    # initialzie a list of coordinates that will be ordered
    # such that the first entry in the list is the top-left,
    # the second entry is the top-right, the third is the
    # bottom-right, and the fourth is the bottom-left
    rect = np.zeros((4, 2), dtype = "float32")
    # the top-left point will have the smallest sum, whereas
    # the bottom-right point will have the largest sum
    s = pts.sum(axis = 1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]
    # now, compute the difference between the points, the
    # top-right point will have the smallest difference,
    # whereas the bottom-left will have the largest difference
    diff = np.diff(pts, axis = 1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]
    # return the ordered coordinates
    return rect

def process_scan(image_bytes, tasks):
    # Load image
    nparr = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edged = cv2.Canny(blurred, 75, 200)

    # Find contours
    cnts, _ = cv2.findContours(edged.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    docCnt = None

    # Ensure at least one contour was found
    if len(cnts) > 0:
        # Sort contours by size
        cnts = sorted(cnts, key=cv2.contourArea, reverse=True)
        
        # We are looking for the PAGE contour? Or the MARKERS?
        # Finding 4 separate markers is robust but requires logic to group them.
        # Finding the whole page (A4) is easier if background is contrasting.
        # Let's assume the user takes a photo of the page with some border.
        
        # Simple approach: Find 4 largest square-ish contours?
        # Let's try to find the "Page" first.
        for c in cnts:
            peri = cv2.arcLength(c, True)
            approx = cv2.approxPolyDP(c, 0.02 * peri, True)
            if len(approx) == 4:
                docCnt = approx
                break

    if docCnt is None:
         # Fallback: Assume the whole image is the page?
         # Or return error.
         # For robustness MVP, let's just use the whole image if no clear paper found?
         # No, perspective will be wrong.
         # Let's try to detect the 4 black markers specifically if page detection fails.
         # For now, let's check if we found a doc.
         pass
         
    # If we found a document processing is better.
    # Warping
    if docCnt is not None:
        pts = docCnt.reshape(4, 2)
        rect = order_points(pts)
        (tl, tr, br, bl) = rect
        
        # Width of new image
        widthA = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
        widthB = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
        maxWidth = max(int(widthA), int(widthB))

        # Height
        heightA = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
        heightB = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
        maxHeight = max(int(heightA), int(heightB))
        
        dst = np.array([
            [0, 0],
            [maxWidth - 1, 0],
            [maxWidth - 1, maxHeight - 1],
            [0, maxHeight - 1]], dtype = "float32")
            
        M = cv2.getPerspectiveTransform(rect, dst)
        warped = cv2.warpPerspective(gray, M, (maxWidth, maxHeight))
    else:
        # If no countour found, just use the image as is (assume scanned flat)
        warped = gray
        maxHeight, maxWidth = warped.shape

    # Now we have a flattened A4 (approx) image.
    # We need to map our PDF coordinates to this image.
    # PDF coordinates:
    # Width: PAGE_WIDTH (595), Height: PAGE_HEIGHT (841)
    # Checkbox: (MARGIN_X + 60, y - 15) size 20x20. 'y' starts at START_Y and goes down.
    
    scale_x = maxWidth / PAGE_WIDTH
    scale_y = maxHeight / PAGE_HEIGHT
    
    # We iterate tasks and check that specific region
    results = {}
    current_y = START_Y
    
    # We should re-threshold the warped image to binary
    thresh = cv2.threshold(warped, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    
    for task in tasks:
        if current_y < MARGIN_Y + MARKER_SIZE + 50:
            break
            
        # PDF Coords
        # The rect was drawn at (cb_x, cb_y) with size CHECKBOX_SIZE
        # In PDF, Y starts at bottom.
        # In Grid/Image, Y starts at top.
        # Convert PDF Y to Image Y?
        # reportlab (0,0) is bottom-left.
        # Image (0,0) is top-left.
        # So PDF y=800 is Image y = (PAGE_HEIGHT - 800)
        
        pdf_cb_x = MARGIN_X + 60
        pdf_cb_y = current_y - 15
        
        # Convert to Image coords
        # Inverted Y
        # y_from_top = PAGE_HEIGHT - (pdf_cb_y + CHECKBOX_SIZE) # Top of box
        # actually reportlab rect (x, y, w, h): (x, y) is bottom-left corner of rect.
        # So top of rect is y+h.
        
        pdf_top = pdf_cb_y + CHECKBOX_SIZE
        pdf_bottom = pdf_cb_y
        
        img_y_top = (PAGE_HEIGHT - pdf_top) * scale_y
        img_y_bottom = (PAGE_HEIGHT - pdf_bottom) * scale_y
        img_x_left = pdf_cb_x * scale_x
        img_x_right = (pdf_cb_x + CHECKBOX_SIZE) * scale_x
        
        # Add some margin/padding to be safe? Or shrink to avoid border lines?
        # Better shrink 20% to avoid reading the box border itself as filled
        roi_margin = 4
        
        y1 = int(img_y_top + roi_margin)
        y2 = int(img_y_bottom - roi_margin)
        x1 = int(img_x_left + roi_margin)
        x2 = int(img_x_right - roi_margin)
        
        # Safety
        if x1 < 0: x1 = 0
        if y1 < 0: y1 = 0
        if x2 > maxWidth: x2 = maxWidth
        if y2 > maxHeight: y2 = maxHeight
        
        # Extract ROI
        roi = thresh[y1:y2, x1:x2]
        
        # Count non-zero pixels (white pixels in thresholded inverted image = dark marks)
        total_pixels = roi.size
        if total_pixels == 0:
            continue
            
        non_zero = cv2.countNonZero(roi)
        fill_ratio = non_zero / total_pixels
        
        # Threshold for "Checked"
        # If > 30% is filled, assume checked.
        is_checked = fill_ratio > 0.3
        
        results[task.id] = is_checked
        
        current_y -= LINE_HEIGHT
        
    return results
