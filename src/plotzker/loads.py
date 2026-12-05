"""Load magnitudes shared by the FEM load cases. Every value is ASSUMED until measured.

Forces in N, torques in N·mm, accelerations in mm/s². One place to refine them: part
definitions read these, they don't repeat them (docs/fem.md).
"""

from cadder.loads import BeltLoads, G, MotorLoads

#: ASSUMED: peak acceleration of the axes (firmware cap; the pen allows no more)
ACCELERATION = 3000.0
#: ASSUMED: gantry mass (it includes the X motor) and the carriage with its tool head (kg)
GANTRY_KG = 1.5
CARRIAGE_HEAD_KG = 0.25

#: The NEMA17s on their mounts, driving 20T pulleys. ASSUMED: holding torque 0.4 N·m (the most
#: a jam can add), motor mass 0.28 kg
MOTOR_LOADS = MotorLoads(stall_torque=400.0, weight=0.28 * G)

#: Each belt run. ASSUMED: preload 40 N, set when tensioning, acts continuously; at a jam the
#: driven run gains the motor's stall share (real drive forces, gantry mass × acceleration,
#: 2-3 N, are far below it)
X_BELT_LOADS = BeltLoads(preload_n=40.0, dynamic_n=MOTOR_LOADS.jam_share)
Y_BELT_LOADS = BeltLoads(preload_n=40.0, dynamic_n=MOTOR_LOADS.jam_share)

#: ASSUMED: a hand or a curled sheet knocks the pen sideways (N, short)
PEN_KNOCK = 20.0
#: ASSUMED: servo stall force at the horn tip: 1.9 kg·cm / 17 mm (N)
SERVO_STALL = 1.9 * G * 10 / 17
#: ASSUMED: pen pressure (80 g, the top of the design range) and the drag it causes (N)
PEN_PRESSURE = 0.080 * G
PEN_DRAG = 0.5 * PEN_PRESSURE
#: ASSUMED: pen tip height above the baseboard for the knock levers (mm, middle of the media)
PEN_TIP_Z = 22.5

#: ASSUMED: preload a screw keeps on a printed foot once the PETG under its head has crept (N):
#: a 4 × 25 mm wood screw driven snug into the baseboard, and an M5 bolt tightened into its nut.
#: Kept low on purpose (a hand-tightened M5 starts near 2 kN); to be measured
WOOD_SCREW_PRELOAD = 150.0
M5_PRELOAD = 300.0
