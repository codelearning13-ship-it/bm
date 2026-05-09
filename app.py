from flask import Flask, request, jsonify
from flask_cors import CORS
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import os

app = Flask(__name__)
CORS(app)

scope = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive"
]

creds = ServiceAccountCredentials.from_json_keyfile_name(
    "credentials.json",
    scope
)

client = gspread.authorize(creds)
sheet = client.open("BM_STOCK").worksheet("sheet5")


@app.route('/')
def health():
    return jsonify({
        'success': True,
        'message': 'BM Stock API Running'
    })


@app.route('/check_stock', methods=['POST'])
def check_stock():
    try:
        data = request.json

        category = data['category']
        size = data['size']
        name = data['name']

        records = sheet.get_all_records()

        for row in records:
            if (
                str(row.get('Category', '')).strip() == category and
                str(row.get('Size', '')).strip() == size and
                str(row.get('Name', '')).strip().lower() == name.strip().lower()
            ):
                return jsonify({
                    'success': True,
                    'stock': row['Stock']
                })

        return jsonify({
            'success': False,
            'message': 'Material not found in sheet'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/bulk_add_stock', methods=['POST'])
def bulk_add_stock():
    try:
        items = request.json
        records = sheet.get_all_records()

        for item in items:
            found = False

            for i, row in enumerate(records):
                if (
                    str(row.get('Category', '')).strip() == item['category'] and
                    str(row.get('Size', '')).strip() == item['size'] and
                    str(row.get('Name', '')).strip().lower() == item['name'].strip().lower()
                ):
                    current = int(row['Stock'])
                    new_stock = current + int(item['qty'])

                    sheet.update_cell(i + 2, 4, new_stock)
                    records[i]['Stock'] = new_stock

                    found = True
                    break

            if not found:
                sheet.append_row([
                    item['category'],
                    item['size'],
                    item['name'],
                    int(item['qty'])
                ])

                records.append({
                    'Category': item['category'],
                    'Size': item['size'],
                    'Name': item['name'],
                    'Stock': int(item['qty'])
                })

        return jsonify({
            'success': True,
            'message': 'Bulk Stock Added Successfully'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/bulk_deduct_stock', methods=['POST'])
def bulk_deduct_stock():
    try:
        items = request.json
        records = sheet.get_all_records()

        for item in items:
            matched = False

            for i, row in enumerate(records):
                if (
                    str(row.get('Category', '')).strip() == item['category'] and
                    str(row.get('Size', '')).strip() == item['size'] and
                    str(row.get('Name', '')).strip().lower() == item['name'].strip().lower()
                ):
                    matched = True

                    current = int(row['Stock'])
                    qty = int(item['qty'])

                    if qty > current:
                        return jsonify({
                            'success': False,
                            'message': f'Not enough stock for "{item["name"]}" (available: {current}, requested: {qty})'
                        })

                    new_stock = current - qty

                    sheet.update_cell(i + 2, 4, new_stock)
                    records[i]['Stock'] = new_stock
                    break

            if not matched:
                return jsonify({
                    'success': False,
                    'message': f'Material not found: "{item["name"]}"'
                })

        return jsonify({
            'success': True,
            'message': 'Bulk Stock Deducted Successfully'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5001))
    app.run(host='0.0.0.0', port=port)