import os
import requests
import time
import math
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)  # Enable CORS to allow your frontend to call this API

# --- Configuration ---
# The API that provides the official game results
RESULT_API_URL = "https://draw.ar-lottery01.com/WinGo/WinGo_30S/GetHistoryIssuePage.json"

def get_external_game_result():
    """
    Fetches the latest game result from the external lottery API.
    """
    try:
        # Adding a timestamp to prevent caching
        params = {'ts': int(time.time() * 1000)}
        response = requests.get(RESULT_API_URL, params=params, timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            # Safety check for data structure
            if data and data.get('data') and data['data'].get('list'):
                return data['data']['list'][0] # Return the most recent result
        return None
    except Exception as e:
        print(f"Error fetching external API: {e}")
        return None

def calculate_prediction_logic(period_number):
    """
    Replicates the JavaScript calculatePrediction logic.
    (shortPeriod * 2 + 5 * shortPeriod + 5) % 10
    """
    try:
        period_str = str(period_number)
        # Extract last 5 digits
        short_period = int(period_str[-5:]) if len(period_str) > 5 else int(period_str)
        
        # Formula from your JS: (shortPeriod * 2 + 5 * shortPeriod + 5) % 10
        # Simplifies to: shortPeriod * 7 + 5
        result_number = (short_period * 2 + 5 * short_period + 5) % 10
        
        prediction = 'SMALL' if result_number <= 4 else 'BIG'
        return prediction, result_number
    except Exception:
        return 'ERROR', None

@app.route('/api/predict', methods=['GET'])
def get_prediction():
    """
    Main endpoint: Fetches current period, calculates prediction, 
    checks actual result, and determines status.
    """
    external_data = get_external_game_result()
    
    # Default values
    period = 'N/A'
    prediction = 'N/A'
    actual = 'N/A'
    status = 'pending'
    icon = 'https://img.icons8.com/ios-filled/50/000000/hourglass.png' # Icon for pending
    number = None

    if external_data:
        period = external_data.get('issueNumber', 'N/A')
        winning_number_str = external_data.get('number', '0')
        
        # 1. Calculate Prediction
        prediction, number = calculate_prediction_logic(period)
        
        # 2. Determine Actual
        try:
            winning_num = int(winning_number_str)
            actual = 'SMALL' if winning_num <= 4 else 'BIG'
            
            # 3. Determine Status and Icon
            # Note: If the API returns the *current* round that hasn't ended yet, 
            # the 'number' field might not be present or valid.
            # We assume if a number exists, the round is over.
            if winning_num is not None:
                if prediction == actual:
                    status = 'win'
                    icon = 'https://img.icons8.com/color/96/trophy--v1.png' # Win Icon
                else:
                    status = 'loss'
                    icon = 'https://img.icons8.com/color/96/multiply--v1.png' # Loss Icon
        except ValueError:
            status = 'pending'
            icon = 'https://img.icons8.com/ios-filled/50/000000/hourglass.png'

    else:
        # Fallback if external API fails
        period = "API Error"
        prediction = "API Error"

    response_data = {
        "period": period,
        "prediction": prediction,
        "actual": actual,
        "status": status,
        "icon": icon
    }

    return jsonify(response_data)

@app.route('/', methods=['GET'])
def home():
    return jsonify({"message": "Wingo Prediction API is running!"})

# For local testing
if __name__ == '__main__':
    app.run(debug=True, port=5000)
