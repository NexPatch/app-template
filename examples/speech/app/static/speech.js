// Record, transcribe, read aloud (app/speech.py). The recording starts only
// on a click, and the browser asks for the microphone then.
const box = document.querySelector("[data-speech]");
if (box) {
  const record = box.querySelector("[data-record]");
  const say = box.querySelector("[data-say]");
  const text = box.querySelector("textarea");
  const status = box.querySelector("[role=status]");
  const words = box.dataset;
  let recorder = null;

  async function post(path, body, type) {
    const answer = await fetch(path, { method: "POST", body, headers: { "Content-Type": type } });
    if (!answer.ok) throw new Error(String(answer.status));
    return answer;
  }

  async function transcribe(chunks, type) {
    status.textContent = words.working;
    record.disabled = true;
    try {
      const answer = await post("/speech/transcribe", new Blob(chunks), type);
      text.value = (await answer.json()).text;
      status.textContent = "";
    } catch {
      status.textContent = words.failed;
    } finally {
      record.disabled = false;
    }
  }

  record.addEventListener("click", async () => {
    if (recorder) return recorder.stop();
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      status.textContent = words.noMicrophone;
      return;
    }
    const chunks = [];
    recorder = new MediaRecorder(stream);
    recorder.addEventListener("dataavailable", (event) => chunks.push(event.data));
    recorder.addEventListener("stop", () => {
      const type = recorder.mimeType;
      recorder = null;
      stream.getTracks().forEach((track) => track.stop());
      record.textContent = words.start;
      transcribe(chunks, type);
    });
    recorder.start();
    record.textContent = words.stop;
    status.textContent = words.recording;
  });

  say.addEventListener("click", async () => {
    if (!text.value.trim()) return;
    say.disabled = true;
    // Decoded here: the page's security policy plays no blob: address.
    const audio = new AudioContext();
    try {
      const answer = await post("/speech/say", text.value, "text/plain;charset=utf-8");
      const source = audio.createBufferSource();
      source.buffer = await audio.decodeAudioData(await answer.arrayBuffer());
      source.connect(audio.destination);
      source.addEventListener("ended", () => audio.close());
      source.start();
      status.textContent = "";
    } catch {
      audio.close();
      status.textContent = words.failed;
    } finally {
      say.disabled = false;
    }
  });
}
