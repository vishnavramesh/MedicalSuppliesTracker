# Quick Start Guide - Medical Supplies Tracker

## Starting the Application

You need **two terminal windows** - one for backend, one for frontend.

### Terminal 1: Start Backend (C++)

```bash
cd /Users/vishnavramesh/cpp_projects/medical_supplies_tracker/backend_cpp
./server
```

**Or use the startup script:**
```bash
cd /Users/vishnavramesh/cpp_projects/medical_supplies_tracker/backend_cpp
./start_cpp_backend.sh
```

You should see:
```
Starting Medical Supplies Tracker API server on port 8000
API available at http://localhost:8000
```

**Keep this terminal open!**

---

### Terminal 2: Start Frontend

**Option A: Using the startup script (easiest)**
```bash
cd /Users/vishnavramesh/cpp_projects/medical_supplies_tracker
./start_frontend.sh
```

**Option B: Manual start**
```bash
cd /Users/vishnavramesh/cpp_projects/medical_supplies_tracker/frontend
python3 -m http.server 8080
```

You should see:
```
Serving HTTP on :: port 8080 (http://[::]:8080/) ...
```

**Keep this terminal open too!**

---

### Step 3: Open in Browser

Open your browser and go to:
```
http://localhost:8080
```

You should see the Medical Supplies Tracker interface!

---

## All Commands at a Glance

**Terminal 1 (Backend):**
```bash
cd /Users/vishnavramesh/cpp_projects/medical_supplies_tracker/backend_cpp
./server
```

**Terminal 2 (Frontend):**
```bash
cd /Users/vishnavramesh/cpp_projects/medical_supplies_tracker
./start_frontend.sh
```

**Browser:**
- Open: `http://localhost:8080`

---

## Troubleshooting

### "Port 8000 already in use"
- Stop any other backend servers running on port 8000
- Check: `lsof -i :8000`
- Kill process: `kill <PID>`

### "Port 8080 already in use"
- Use a different port: `python3 -m http.server 8081`
- Or stop the process using port 8080

### Frontend can't connect to backend
- Make sure backend is running on port 8000
- Check: `curl http://localhost:8000/api/locations`
- Should return JSON data

### Can't see the map
- Make sure you have internet connection (map tiles need to load)
- Check browser console (F12) for errors

---

## Stopping the Servers

- **Backend**: Press `Ctrl+C` in Terminal 1
- **Frontend**: Press `Ctrl+C` in Terminal 2

---

## Next Steps

Once both servers are running:
1. Go to `http://localhost:8080` in your browser
2. Click **INVENTORY** tab to add items
3. Click **TRACKING** tab to create shipments
4. Click **MAP** tab to see visual tracking

Enjoy! 🚀
