import json
from urllib.request import Request, urlopen

url = 'https://dev-services.tail180342.ts.net/webhook/hospital-directory'
origin = 'http://localhost:8080'
with urlopen(Request(url, headers={'Origin': origin}), timeout=15) as response:
    assert response.headers['Access-Control-Allow-Origin'] == origin
    rows = json.load(response)['directory']
assert all(set(row) == {'specialty', 'doctors'} for row in rows)
catalog = {row['specialty']: row['doctors'] for row in rows}
assert len(catalog) == len(rows) == 28
assert sum(map(len, catalog.values())) == 83
assert not catalog['Neurología']
assert 'Dra. Mireya Jass' in catalog['Dermatología']
print('OK directorio, 28 especialidades, 83 perfiles')
