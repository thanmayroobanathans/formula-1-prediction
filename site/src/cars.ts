/** The three garage cars: plain data, no three.js import, so the first-load bundle stays small. */
export type CarId = "1984" | "1998" | "2026";

export interface CarInfo {
  id: CarId;
  name: string;
  engine: string;
  signature: string;
  cylinders: number; // drives the engine synth (firing frequency)
  redline: number;
}

export const CARS: CarInfo[] = [
  { id: "1984", name: "1984 Turbo", engine: "1.5 L turbo four", signature: "Flat floor · tall rear wing · no halo", cylinders: 4, redline: 11000 },
  { id: "1998", name: "1998 V10", engine: "3.0 L V10", signature: "Raised nose · grooved tyres · narrow track", cylinders: 10, redline: 17000 },
  { id: "2026", name: "2026 Ground Effect", engine: "1.6 L V6 turbo-hybrid", signature: "Halo · venturi floor · active aero", cylinders: 6, redline: 13000 },
];
