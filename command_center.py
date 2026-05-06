import numpy as np
import plotly.graph_objects as go
import zmq
import webbrowser
import os

# --- 1. NETWORK SETUP (The Subscriber) ---
print("[OK] COMMAND CENTER ONLINE: Connecting to Edge Radar...")
context = zmq.Context()
socket = context.socket(zmq.SUB)
socket.connect("tcp://127.0.0.1:5555")
socket.setsockopt_string(zmq.SUBSCRIBE, "") # Listen to everything

NUM_DRONES = 100
STEPS = 50 # We will capture 50 frames of live data
TARGET = np.array([0.0, 0.0, 0.0])
INTERCEPTOR_SPEED = 60

# --- 2. DEFENSE SYSTEM INITIALIZATION ---
est_p = None
est_v = np.zeros((NUM_DRONES, 3))
ALPHA, BETA, DT = 0.4, 0.05, 1

interceptor_pos = np.array([0.0, 0.0, 0.0])
interception_point = None

frame_data = []

print("[OK] Intercepting live radar feed...")

# --- 3. THE SENSOR FUSION LOOP (Catching the data mid-air) ---
for step in range(STEPS):
    # Receive the raw bytes from the network and convert them back to a math matrix
    message = socket.recv()
    noisy_positions = np.frombuffer(message).reshape((NUM_DRONES, 3))
    
    if est_p is None:
        est_p = noisy_positions.copy() # First read
        
    # Alpha-Beta Tracking Filter
    pred_p = est_p + (est_v * DT)
    residual = noisy_positions - pred_p
    est_p = pred_p + (ALPHA * residual)
    est_v = est_v + ((BETA * residual) / DT)
    
    # Real-Time Threat Engine (TTI)
    vectors_to_target = TARGET - est_p
    dist_to_target = np.linalg.norm(vectors_to_target, axis=1)
    norm_dirs = vectors_to_target / np.where(dist_to_target[:, np.newaxis] == 0, 1, dist_to_target[:, np.newaxis])
    approach_speeds = np.sum(est_v * norm_dirs, axis=1)
    tti = np.where(approach_speeds > 0, dist_to_target / approach_speeds, np.inf)
    
    top_5_threats = np.argsort(tti)[:5]

    # --- UPDATED: CYBER-TAKEOVER LOGIC (The "Cloudflare" Move) ---
    primary_target_id = top_5_threats[0]

    if interception_point is None:
        # Interceptor movement logic (Standard Lead Pursuit)
        lead_time = min(tti[primary_target_id], 3)
        future_pos = est_p[primary_target_id] + (est_v[primary_target_id] * lead_time)
        int_dir = future_pos - interceptor_pos
        dist_to_int = np.linalg.norm(int_dir)
        if dist_to_int > 0:
            interceptor_pos += (int_dir / dist_to_int) * min(INTERCEPTOR_SPEED, dist_to_int)

        # TRIGGER: Electronic Warfare Signal (Radius = 150m)
        dist_to_all = np.linalg.norm(est_p - interceptor_pos, axis=1)
        if np.any(dist_to_all < 50):  # Signal broadcast distance
            interception_point = interceptor_pos.copy()
            hacked_indices = np.where(dist_to_all < 150)[0]
            print(f"[!] CYBER-TAKEOVER: Autonomy stack bypassed for {len(hacked_indices)} drones!")

    # Save Frame Data (Track hacked drones separately)
    hacked_mask = (np.linalg.norm(est_p - (interception_point if interception_point is not None else np.array([9999, 9999, 9999])), axis=1) < 150)

    frame_data.append({
        'norm_x': est_p[~hacked_mask, 0].copy(), 'norm_y': est_p[~hacked_mask, 1].copy(), 'norm_z': est_p[~hacked_mask, 2].copy(),
        'hacked_x': est_p[hacked_mask, 0].copy(), 'hacked_y': est_p[hacked_mask, 1].copy(), 'hacked_z': est_p[hacked_mask, 2].copy(),
        'int_x': [interceptor_pos[0]], 'int_y': [interceptor_pos[1]], 'int_z': [interceptor_pos[2]],
        'exp_x': [interception_point[0]] if interception_point is not None else [None],
        'exp_y': [interception_point[1]] if interception_point is not None else [None],
        'exp_z': [interception_point[2]] if interception_point is not None else [None]
    })

print("[OK] Data buffered. Rendering Dashboard...")

# --- 4. THE DASHBOARD RENDERER ---
fig = go.Figure()

# Base Traces
fig.add_trace(go.Scatter3d(x=[TARGET[0]], y=[TARGET[1]], z=[TARGET[2]], mode='markers', marker=dict(size=10, color='red', symbol='cross'), name='AWS Data Center'))
fig.add_trace(go.Scatter3d(x=frame_data[0]['norm_x'], y=frame_data[0]['norm_y'], z=frame_data[0]['norm_z'], mode='markers', marker=dict(size=4, color='green', opacity=0.7), name='Tracked (Normal)'))
fig.add_trace(go.Scatter3d(x=frame_data[0]['hacked_x'], y=frame_data[0]['hacked_y'], z=frame_data[0]['hacked_z'], mode='markers', marker=dict(size=6, color='gold', symbol='diamond-open'), name='Hacked/Compromised'))
fig.add_trace(go.Scatter3d(x=frame_data[0]['int_x'], y=frame_data[0]['int_y'], z=frame_data[0]['int_z'], mode='markers', marker=dict(size=6, color='blue', symbol='diamond'), name='EW Transmitter'))
fig.add_trace(go.Scatter3d(x=[None], y=[None], z=[None], mode='markers', marker=dict(size=30, color='orange', opacity=0.8), name='Takeover Point'))

# Animation Frames
frames = []
for i in range(STEPS):
    frames.append(go.Frame(data=[
        go.Scatter3d(x=[TARGET[0]], y=[TARGET[1]], z=[TARGET[2]]),
        go.Scatter3d(x=frame_data[i]['norm_x'], y=frame_data[i]['norm_y'], z=frame_data[i]['norm_z']),
        go.Scatter3d(x=frame_data[i]['hacked_x'], y=frame_data[i]['hacked_y'], z=frame_data[i]['hacked_z']),
        go.Scatter3d(x=frame_data[i]['int_x'], y=frame_data[i]['int_y'], z=frame_data[i]['int_z']),
        go.Scatter3d(x=frame_data[i]['exp_x'], y=frame_data[i]['exp_y'], z=frame_data[i]['exp_z'])
    ], name=str(i)))

fig.frames = frames

fig.update_layout(
    title="Phase 5: Distributed Counter-Swarm Dashboard (ZMQ Network Stream)",
    scene=dict(xaxis=dict(range=[-100, 1200]), yaxis=dict(range=[-100, 1200]), zaxis=dict(range=[0, 600])),
    updatemenus=[dict(type="buttons", buttons=[
            dict(label="PLAY INTERCEPT", method="animate", args=[None, dict(frame=dict(duration=100, redraw=True), fromcurrent=True)]),
        ])]
)

# --- 5. AUTOMATICALLY OPEN IN BROWSER ---
output_file = "live_dashboard.html"
fig.write_html(output_file)

# This line forces Python to open the file in your default web browser instantly
file_path = f"file://{os.path.realpath(output_file)}"
webbrowser.open(file_path)
print("[OK] Dashboard successfully launched in browser!")