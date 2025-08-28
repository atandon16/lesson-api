from flask import Flask, jsonify, request
import sqlite3
import secrets
import logging
import json

app = Flask(__name__)
logging.basicConfig(filename='log.txt', level=logging.INFO, format='%(asctime)s - %(message)s')

def load_tokens():
    try:
        with open('tokens.txt', 'r') as f:
            return set(f.read().splitlines())
    except FileNotFoundError:
        return set()

def save_token(token):
    with open('tokens.txt', 'a') as f:
        f.write(token + '\n')

tokens = load_tokens()

def log_request_response(req, resp, status_code):
    log_entry = {
        "method": req.method,
        "url": req.path,
        "request_body": req.json,
        "response": resp,
        "status_code": status_code
    }
    logging.info(json.dumps(log_entry, indent=2))

def generate_token():
    token = secrets.token_hex(16)
    tokens.add(token)
    save_token(token)
    return token

if not tokens:
    save_token(generate_token())

def get_db_connection():
    conn = sqlite3.connect('main.sqlite')
    conn.row_factory = sqlite3.Row 
    return conn

def authenticate_request():
    token = request.headers.get('Authorization')
    print(token)
    if not token or token not in tokens:
        return False
    return True

@app.route('/api/generate_token', methods=['POST'])
def generate_dev_token():
    if not authenticate_request():
        return jsonify({"error": "Unauthorized request."}), 401
    return jsonify({"token": generate_token()})

@app.route('/api/s1', methods=['GET'])
def get_record_by_id():
    record_id = request.args.get('id')

    if not record_id:
        return jsonify({"error": "Missing 'id' parameter in the request."}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        query = "SELECT id, date, seminars, l1, l2, l3, l4, last_event FROM s1 WHERE id = ?"
        cursor.execute(query, (record_id,))
        row = cursor.fetchone()
        conn.close()

        if row:
            return jsonify(dict(row))
        else:
            return jsonify({"error": "Record not found."}), 404

    except sqlite3.Error as e:
        return jsonify({"error": "Database error: " + str(e)}), 500

@app.route('/api/s1/update', methods=['POST'])
def update_lesson_completion():
    if not authenticate_request():
        response = {"error": "Unauthorized request."}
        log_request_response(request, response, 401)
        return jsonify(response), 401

    data = request.json
    record_id = data.get('id')
    lesson_key = data.get('lesson')
    if lesson_key == "lesson four":
        lesson_key = "l4"
    elif lesson_key == "lesson three":
        lesson_key = "l3"
    elif lesson_key == "lesson two":
        lesson_key = "l2"
    elif lesson_key == "lesson one":
        lesson_key = "l1"
    lesson_value = data.get('value')

    if not record_id or lesson_key not in ['l1', 'l2', 'l3', 'l4'] or lesson_value not in [0, 1]:
        response = {"error": "Invalid 'id', 'lesson', or 'value' parameter."}
        log_request_response(request, response, 400)
        return jsonify(response), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        query = f"UPDATE s1 SET {lesson_key} = ? WHERE id = ?"
        cursor.execute(query, (lesson_value, record_id))
        conn.commit()
        conn.close()

        response = {"message": "Lesson completion updated successfully."}
        log_request_response(request, response, 200)
        return jsonify(response)

    except sqlite3.Error as e:
        response = {"error": "Database error: " + str(e)}
        log_request_response(request, response, 500)
        return jsonify(response), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
