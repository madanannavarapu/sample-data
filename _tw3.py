import urllib.request, json, time
base = 'http://localhost:5001'


def post(path, payload):
    r = urllib.request.Request(
        base + path, data=json.dumps(payload).encode(),
        headers={'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(r))


post('/api/score_thesis', {'thesis_id': 'T20260928222028681200',
                           'hit': True, 'magnitude_error': 1.2})
post('/api/rank_call',
     {'thesis_id': 'T20260928222028681200', 'instrument': 'HDFCBANK',
      'factor_names': ['momentum', 'trend', 'regime', 'catalyst',
                       'valuation', 'quality'],
      'factor_scores': [0.25, 0.3, 0.4, 0.5, 0.2, 0.3],
      'confidence_bucket': 'moderate'})
for i in range(20):
    time.sleep(30)
    st = json.load(urllib.request.urlopen(
        base + '/api/versus_status?job_id=Ja76838'))
    print(i, st.get('status'))
    if st.get('status') == 'done':
        print(json.dumps(st.get('bout'), ensure_ascii=True)[:800])
        break
