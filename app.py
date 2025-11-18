import os
from flask import Flask, request, render_template_string
from google.cloud import storage, vision

app = Flask(__name__)

# Read bucket name from environment variable
BUCKET_NAME = os.getenv("BUCKET_NAME")

# Create clients for Storage and Vision
storage_client = storage.Client()
vision_client = vision.ImageAnnotatorClient()

# Simple HTML templates as strings
INDEX_HTML = """
<!doctype html>
<html>
  <head>
    <title>Smart Image Analyzer</title>
  </head>
  <body>
    <h1>Smart Image Analyzer</h1>
    <form action="/analyze" method="post" enctype="multipart/form-data">
      <p>Select an image:</p>
      <input type="file" name="image" accept="image/*" required>
      <button type="submit">Upload & Analyze</button>
    </form>
  </body>
</html>
"""

RESULT_HTML = """
<!doctype html>
<html>
  <head>
    <title>Analysis Result</title>
  </head>
  <body>
    <h1>Analysis Result</h1>
    <p><strong>File:</strong> {{ filename }}</p>

    {% if labels %}
      <h2>Detected Labels:</h2>
      <ul>
        {% for label in labels %}
          <li>{{ label.description }} — {{ "%.2f"|format(label.score * 100) }}%</li>
        {% endfor %}
      </ul>
    {% else %}
      <p>No labels detected.</p>
    {% endif %}

    <p><a href="/">Analyze another image</a></p>
  </body>
</html>
"""


@app.route("/", methods=["GET"])
def index():
    return render_template_string(INDEX_HTML)


@app.route("/analyze", methods=["POST"])
def analyze():
    if "image" not in request.files:
        return "No image uploaded", 400

    file = request.files["image"]
    if file.filename == "":
        return "Empty filename", 400

    filename = file.filename

    # Read file bytes for Vision API
    image_bytes = file.read()

    # Optional: upload to Cloud Storage for practice
    if BUCKET_NAME:
        bucket = storage_client.bucket(BUCKET_NAME)
        blob = bucket.blob(filename)
        blob.upload_from_string(image_bytes, content_type=file.mimetype)

    # Call Vision API for label detection
    image = vision.Image(content=image_bytes)
    response = vision_client.label_detection(image=image)

    if response.error.message:
        return f"Vision API error: {response.error.message}", 500

    labels = response.label_annotations

    return render_template_string(
        RESULT_HTML,
        filename=filename,
        labels=labels,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)
