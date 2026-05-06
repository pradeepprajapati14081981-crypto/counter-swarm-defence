import numpy as np
import zmq
import time

# --- 1. NETWORK SETUP (The Publisher) ---
context = zmq.Context()
socket = context.socket(zmq.PUB)
socket.bind("tcp://127.0.0.1:5555") # Broadcasting locally on port 5555

print("[OK] EDGE RADAR ONLINE: Broadcasting telemetry on port 5555...")
print("Waiting 3 seconds before spawning swarm...\n")
time.sleep(3)

# --- 2. INITIALIZATION ---
NUM_DRONES = 100
SPEED = 25
TARGET = np.array([0.0, 0.0, 0.0])
RADAR_NOISE_STD_DEV = 15

positions = np.column_stack((
    np.random.normal(1000, 100, NUM_DRONES),
    np.random.normal(1000, 100, NUM_DRONES),
    np.random.normal(500, 50, NUM_DRONES)
))

step = 0

# --- 3. THE SENSOR LOOP ---
while True: # Runs infinitely until you kill it
    # Move the true drones
    directions = TARGET - positions
    distances = np.linalg.norm(directions, axis=1)[:, np.newaxis]
    distances_safe = np.where(distances == 0, 1, distances)
    directions = directions / distances_safe
    
    move_distance = np.minimum(distances.flatten(), SPEED)
    positions += directions * move_distance[:, np.newaxis]
    
    # Generate the messy radar data
    noisy_positions = positions + np.random.normal(0, RADAR_NOISE_STD_DEV, positions.shape)
    
    # --- NETWORK BROADCAST ---
    # We convert the numpy matrix into raw bytes so it transmits instantly
    socket.send(noisy_positions.tobytes())
    
    print(f"[Tick {step}] [BROADCAST] Broadcasted raw radar ping for {NUM_DRONES} targets.")
    step += 1
    
    # Simulate a 10Hz radar refresh rate (100 milliseconds per tick)
    time.sleep(0.1)