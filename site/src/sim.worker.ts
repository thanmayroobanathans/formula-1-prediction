import { runSimulation, type SimInput } from "./sim";

self.onmessage = (e: MessageEvent<SimInput>) => {
  const res = runSimulation(e.data);
  (self as unknown as Worker).postMessage(res, [res.traces.buffer, res.median.buffer, res.p10.buffer, res.p90.buffer]);
};
