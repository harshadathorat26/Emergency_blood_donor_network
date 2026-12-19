# Emergency Blood Donor Network
## Start locally on Windows

Extract the entire ZIP to a new folder. Open PowerShell beside manage.py. Use Python 3.12 or newer in an environment that supports the pinned Django version. The included venv belongs to the original computer. These commands do not activate it.

```powershell
python --version
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py check
python manage.py runserver
```

Open http://127.0.0.1:8000/ and sign in. Use Ctrl+F5 if the browser has old CSS or JavaScript. No schema changes were needed. The local database and Git history are from your upload. Keep this archive private. Never serve this project directory as public static files.

## Try two devices

1. Sign up with two distinct accounts. Use fictitious patient details and test phone numbers.
2. On the requester account, use Request Blood. Open Requests → My requests and click the patient name, row or interested count. The page works even before a response arrives.
3. On the other device, save My Donor Profile, then select I can donate on the same request. This makes contact details and the registered city visible to the requester. Select Share live distance and allow location access for this site.
4. On the first device, select Use my live location at the hospital and grant permission. This measures from the requester's device, wherever it is. Both people should keep their pages open and visible. The list checks for updates every eight seconds.
5. Try Live only and a radius, group or profile city. Reset shows everyone. Tap a phone number to call. Stop sharing on either device or mark the request fulfilled. Sharing stops when you leave or hide the tab. Tap again to restart.

## Optional remote test with an existing HTTPS tunnel

A phone accessing your laptop over plain HTTP at a LAN address normally cannot use device geolocation. Use HTTPS. For a short test with a trusted person, use your existing access-controlled HTTPS forwarding for port 8000. Keep it private and use only fake data. For the VS Code forwarded address, copy the hostname only. Stop any existing runserver on port 8000 first. In the same PowerShell window, replace the example hostname below.

```powershell
$env:DEMO_HOST = "replace-me-8000.example.com"
$env:DEMO_SECRET = python -c "import secrets; print(secrets.token_urlsafe(64))"
python manage.py migrate --settings=myproject.demo_settings
python manage.py runserver 127.0.0.1:8000 --settings=myproject.demo_settings --insecure --noreload
```

Use the same forwarded HTTPS link on BOTH devices. The optional demo configuration uses a separate empty gps_demo.sqlite3 database, a fresh secret and secure cookies. Sign up again in this mode. The --insecure flag enables Django's development static file handler with debug off. Use this only during a controlled demonstration. End the tunnel and stop the server afterwards. This is not production hosting.

## How distance works

- The browser asks for high-accuracy location. Depending on device and permissions it may use GPS, Wi-Fi or other signals. PCs can be inaccurate. No app can guarantee that a reported position is authentic.
- The server accepts fixes only from the request owner or a donor who responded to this particular request. Precise coordinates are sent to Django, never returned to the other party. Use HTTPS. Repeated distance comparisons may still reveal an approximate area.
- Live fixes use Django's local-memory cache for up to 60 seconds from capture. Only the latest reading per participant and request is used. No GPS history is added to SQLite. Stop sends a removal request. If a device loses its connection, the old reading ages out. The requester sees changes on the next refresh.
- A green Live distance needs two fresh device readings. A missing reading uses the request city or the donor's saved profile city. These are labelled City estimate. City names are geocoded using OpenStreetMap Nominatim. GPS coordinates are not passed to that service. Estimates between identical city centres may be zero. When no coordinates are available the distance is unknown, sorted last and excluded by radius filtering.
- Ranking and radius use unrounded straight-line kilometres. The display rounds to 0.1 km. Profile city filters the saved city, not a reverse-geocoded location. Responses are interest only, not a medical eligibility check. The existing admin directory still uses profile cities.
- Use one Django process for this version. Separate workers cannot see each other's local-memory cache. Before scaling use a shared expiring cache and atomic session controls across workers, and review access, security and retention for any real-world use.

## Checks

```powershell
python manage.py test myapp
```

The automated Django tests use an isolated database. For movement testing use two devices or two browser profiles and DevTools → Sensors to simulate different locations. A selected location may take a few seconds to appear.
