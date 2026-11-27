import { createRoot } from "react-dom/client";
import { App } from "./App";
import { readPanelData } from "./metrics";
import dataUrl from "../../../docs/benchmarks/final-v1/test-panel.json?url";
import "./style.css";

const root = createRoot(document.getElementById("root")!);
root.render(<main className="status" role="status">Wczytywanie wyników TEST…</main>);

async function start() {
  try {
    const response = await fetch(dataUrl);
    if (!response.ok) throw new Error("Brak pliku z wynikami.");
    root.render(<App data={readPanelData(await response.json())} />);
  } catch {
    root.render(
      <main className="status" role="alert">
        <h1>Nie udało się wczytać wyników TEST</h1>
        <p>Sprawdź plik test-panel.json w docs/benchmarks/final-v1 i odśwież stronę.</p>
      </main>,
    );
  }
}

void start();
