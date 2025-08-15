import re
import json
import requests
from flask import Flask, request, render_template, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = 'your-secret-key'  # Change this to a secure random value in production

AUTH_TOKEN = "Bearer 4104f6e6-e091-3cc0-a163-41a9ebecac16"
COMMON_HEADERS_BASE = {
    "Host": "apps.jazz.com.pk:8243",
    "User-Agent": "okhttp/3.12.1",
    "Connection": "Keep-Alive",
    "Accept-Encoding": "gzip",
    "Content-Type": "application/json; charset=UTF-8",
    "channel": "android",
    "language": "1",
    "buildid": "ac95UegMlsc",
    "appversion": "2.0.7",
    "deviceid": "929c19e490b29cce",
    "authorization": AUTH_TOKEN
}

def validate_msisdn(number):
    return re.fullmatch(r"923\d{9}", number) is not None

def validate_otp(otp):
    return re.fullmatch(r"\d{4,6}", otp) is not None

def extract_session_id(data):
    session_keys = ['sessionID', 'session_id']
    for key in session_keys:
        if key in data and data[key]:
            return data[key]
    if 'data' in data and isinstance(data['data'], dict):
        for key in session_keys:
            if key in data['data'] and data['data'][key]:
                return data['data'][key]

    pattern = re.compile(r'session[_]?id$', re.I)
    def recursive_search(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if pattern.match(k) and v:
                    return v
                res = recursive_search(v)
                if res:
                    return res
        elif isinstance(obj, list):
            for item in obj:
                res = recursive_search(item)
                if res:
                    return res
        return None

    res = recursive_search(data)
    if res:
        return res

    uuid_pattern = re.compile(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}')
    def find_uuid(obj):
        if isinstance(obj, dict):
            for v in obj.values():
                uu = find_uuid(v)
                if uu:
                    return uu
        elif isinstance(obj, list):
            for item in obj:
                uu = find_uuid(item)
                if uu:
                    return uu
        elif isinstance(obj, str):
            match = uuid_pattern.search(obj)
            if match:
                return match.group(0)
        return None

    return find_uuid(data) or ""

def extract_token(data):
    for key in ['token']:
        if key in data and data[key]:
            return data[key]
    if 'data' in data and 'token' in data['data'] and data['data']['token']:
        return data['data']['token']
    return ""

def extract_subtoken(data):
    for key in ['subtoken']:
        if key in data and data[key]:
            return data[key]
    if 'data' in data and 'subtoken' in data['data'] and data['data']['subtoken']:
        return data['data']['subtoken']
    return ""

def pick_latest(val4, val3, val1):
    for val in [val4, val3, val1]:
        if val and val.lower() != "null":
            return val
    return ""

@app.route('/')
def index():
    session.clear()
    return redirect(url_for('parent_msisdn'))

@app.route('/parent_msisdn', methods=['GET', 'POST'])
def parent_msisdn():
    if request.method == 'POST':
        parent_msisdn = request.form.get('parent_msisdn', '').strip()
        if not validate_msisdn(parent_msisdn):
            flash("Invalid parent number format. Please enter a valid Pakistan mobile number starting with 923.")
            return render_template('parent_msisdn.html')
        session['PARENT_MSISDN'] = parent_msisdn
        return redirect(url_for('mobile'))
    return render_template('parent_msisdn.html')

@app.route('/mobile', methods=['GET', 'POST'])
def mobile():
    if request.method == 'POST':
        mobile = request.form.get('mobile', '').strip()
        if not validate_msisdn(mobile):
            flash("Invalid number format. Please enter a valid Pakistan mobile number starting with 923.")
            return render_template('mobile.html')
        session['MOBILE'] = mobile
        return redirect(url_for('offer_id'))
    return render_template('mobile.html')

@app.route('/offer_id', methods=['GET', 'POST'])
def offer_id():
    if request.method == 'POST':
        offer_id = request.form.get('offer_id', '').strip() or "CAMPGN3DAYSONLYTRIALBNDL"
        session['OFFER_ID'] = offer_id

        common_headers = COMMON_HEADERS_BASE.copy()
        extra_empty_headers = [
            "parentPackageInfo", "isGuestUser", "segmentId", "customerId",
            "ecarename", "packageInfo", "csvSegmentId"
        ]
        for key in extra_empty_headers:
            common_headers[key] = ""

        payload = {
            "facebookId": "",
            "hashKey": "ac95UegMlsc",
            "msisdn": session['MOBILE'],
            "uc": "login"
        }

        try:
            r = requests.post(
                "https://apps.jazz.com.pk:8243/jazzecare/1.0.0/generateotpv3",
                headers=common_headers,
                json=payload,
                timeout=10
            )
            resp_data = r.json()
            session['SESSION_ID_STEP1'] = extract_session_id(resp_data)
            session['TOKEN_STEP1'] = extract_token(resp_data)
            session['SUBTOKEN_STEP1'] = extract_subtoken(resp_data)
        except Exception as e:
            flash(f"Error generating OTP: {e}")
            return render_template('offer_id.html')

        flash("OTP generated. Please enter the OTP received.")
        return redirect(url_for('otp'))

    return render_template('offer_id.html')

@app.route('/otp', methods=['GET', 'POST'])
def otp():
    if request.method == 'POST':
        otp = request.form.get('otp', '').strip()
        if not validate_otp(otp):
            flash("Invalid OTP format. Please enter numeric OTP (4-6 digits).")
            return render_template('otp.html')
        session['OTP'] = otp

        common_headers = COMMON_HEADERS_BASE.copy()
        extra_empty_headers = [
            "parentPackageInfo", "isGuestUser", "segmentId", "customerId",
            "ecarename", "packageInfo", "csvSegmentId"
        ]
        for key in extra_empty_headers:
            common_headers[key] = ""

        verify_payload = {
            "childContactName": "",
            "facebook_email": "",
            "facebook_firstname": "",
            "facebook_id": "",
            "facebook_lastname": "",
            "facebook_middlename": "",
            "facebook_name": " ",
            "facebook_nameformat": "",
            "facebook_picture": "",
            "facebook_shortname": "",
            "fcm_id": "",
            "is_he": "0",
            "msisdn": session['MOBILE'],
            "otp": otp,
            "parentCustomerId": "",
            "parentMsisdn": "",
            "referralCode": "",
            "uc": "login",
            "updateFbId": "0"
        }

        try:
            r = requests.post(
                "https://apps.jazz.com.pk:8243/jazzecare/1.0.0/otpVerificationAPI",
                headers=common_headers,
                json=verify_payload,
                timeout=10
            )
            resp_data = r.json()
            session['SESSION_ID_STEP3'] = extract_session_id(resp_data)
            session['TOKEN_STEP3'] = extract_token(resp_data)
            session['SUBTOKEN_STEP3'] = extract_subtoken(resp_data)
        except Exception as e:
            flash(f"Error verifying OTP: {e}")
            return render_template('otp.html')

        flash("OTP verified. Fetching recommended offers...")
        return redirect(url_for('accept_offer'))

    return render_template('otp.html')

@app.route('/accept_offer', methods=['GET'])
def accept_offer():
    headers_step4 = COMMON_HEADERS_BASE.copy()
    headers_step4.update({
        "fcmId": "dxI9231MTzWUWjGZiC_Kpk:APA91bHmeHoBa84EYY63fjlYBZamxos9wc8hGGlSM5McOB0Uaponsiq8zYHA0zk6JSRQBlZ7Ub0XsHTkUw_d5fCRKzwtZoQe4QNJEE1wUtbjHvQ8j4K0tR8",
        "subtoken": "NGVGL0doOFU1YzFnbFdtZ20vL2FWMGVyOCtnNWJGZVhLMVRNcWxuRCtPOD1+dHJ1ZQ==",
        "type": "prepaid",
        "network": "Jazz",
        "parentCustomerId": "1647036",
        "segmentId": "1,11,28,30,32,33,37,38,46,47,48,60,61,62,64,70,75,76,82",
        "customerId": "1647036",
        "parentNetwork": "Jazz",
        "ecarename": "Jazz One",
        "msisdn": session['MOBILE'],
        "parentPackageInfo": "ONE",
        "parentmsisdn": session['PARENT_MSISDN'],
        "parentType": "prepaid",
        "token": "ZVpqeURXb0VaL3l2V2FhT1JFRTc0UUh2M3oyNVVaUFdMTkVBbGNrNDRwcHE0RUJraTdOTGNvY1kzUktlVlVndn50cnVl",
        "isGuestUser": "register",
        "packageInfo": "ONE",
        "csvSegmentId": ""
    })

    payload_step4 = {
        "balance": "1.05",
        "network": "Jazz",
        "type": "prepaid"
    }

    try:
        r = requests.post(
            "https://apps.jazz.com.pk:8243/jazzecare/1.0.0/getrecomendedoffers",
            headers=headers_step4,
            json=payload_step4,
            timeout=10
        )
        resp_data = r.json()
        session4 = extract_session_id(resp_data)
        token4 = extract_token(resp_data)
        subtoken4 = extract_subtoken(resp_data)

        session['SESSION_ID_STEP4'] = session4
        session['TOKEN_STEP4'] = token4
        session['SUBTOKEN_STEP4'] = subtoken4

        session_id = pick_latest(session4, session.get('SESSION_ID_STEP3'), session.get('SESSION_ID_STEP1'))
        token = pick_latest(token4, session.get('TOKEN_STEP3'), session.get('TOKEN_STEP1'))
        subtoken = pick_latest(subtoken4, session.get('SUBTOKEN_STEP3'), session.get('SUBTOKEN_STEP1'))

        session['SESSION_ID'] = session_id
        session['TOKEN'] = token
        session['SUBTOKEN'] = subtoken
   
    except Exception as e:
        flash(f"Error fetching recommended offers: {e}")
        return redirect(url_for('otp'))

    FCM_ID = "dN3YKrGFRGeeolo3hu0psv:APA91bF_QECU7RJIxJWa1F31FvsUj0pHhvNRmQLol8t8uP7f-cWuECVnbYsj9AOHwJSFPubEllEsBFWNh1ZQiO5AuFu5_QhP5-3h6DFcnb2BnGI7z-Q-RRQ"
    BUILDID = "ac95UegMlsc"
    SEGMENT_ID = "1,11,28,30,32,33,37,38,46,47,48,60,61,62,64,70,75,76,82"
    DEVICE_ID = "929c19e490b29cce"
    PARENT_CUSTOMER_ID = "1647036"
    CUSTOMER_ID = "1647036"
    PACKAGE_INFO = "ONE"

    if not session['SESSION_ID'] or not session['TOKEN'] or not session['SUBTOKEN']:
        flash("Tokens or sessionID missing. Please restart and enter manually if needed.")
        return redirect(url_for('parent_msisdn'))

    headers_accept = {
        "Host": "apps.jazz.com.pk:8243",
        "User-Agent": "okhttp/3.12.1",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip",
        "Content-Type": "application/json; charset=UTF-8",
        "fcmId": FCM_ID,
        "channel": "android",
        "subtoken": session['SUBTOKEN'],
        "language": "1",
        "buildid": BUILDID,
        "type": "prepaid",
        "network": "Jazz",
        "authorization": AUTH_TOKEN,
        "parentCustomerId": PARENT_CUSTOMER_ID,
        "segmentId": SEGMENT_ID,
        "customerId": CUSTOMER_ID,
        "parentNetwork": "Jazz",
        "ecarename": "Jazz One",
        "msisdn": session['MOBILE'],
        "parentPackageInfo": PACKAGE_INFO,
        "parentmsisdn": session['PARENT_MSISDN'],
        "appversion": "2.0.7",
        "deviceid": DEVICE_ID,
        "parentType": "prepaid",
        "token": session['TOKEN'],
        "isGuestUser": "register",
        "packageInfo": PACKAGE_INFO,
        "csvSegmentId": ""
    }

    accept_payload = {
        "balance": "",
        "fcmId": FCM_ID,
        "fromDashboard": "0",
        "interactionPointChannel": "",
        "interactionPointName": "",
        "network": "Jazz",
        "offerCode": session['OFFER_ID'],
        "offerName": "Mahana 3GB",
        "sessionID": session['SESSION_ID'],
        "treatmentCode": "1",
        "type": "prepaid",
        "ucType": ""
    }

    try:
        r = requests.post(
            "https://apps.jazz.com.pk:8243/jazzecare/1.0.0/acceptrecomendedoffer",
            headers=headers_accept,
            json=accept_payload,
            timeout=10
        )
        last_resp = r.json() if r.status_code == 200 else {"error": f"HTTP {r.status_code}"}
    except Exception as e:
        last_resp = {"error": str(e)}

    return render_template('result.html', response=last_resp)

@app.route('/cancel')
def cancel():
    session.clear()
    flash('Operation cancelled.')
    return redirect(url_for('parent_msisdn'))

if __name__ == '__main__':
    app.run(debug=True)
    