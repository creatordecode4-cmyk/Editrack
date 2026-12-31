// Plays 16-bit mono PCM at the given rate. A short jitter buffer hides uneven arrival.
// With maxLag (seconds), old sound is skipped so a live listener never falls far behind.
class Player extends AudioWorkletProcessor {
  constructor({ processorOptions: { rate, maxLag = 0 } }) {
    super();
    this.maxLag = rate * maxLag;
    this.chunks = [];
    this.size = 0;
    this.pos = 0;
    this.playing = false;
    this.step = rate / sampleRate;
    this.start = rate * 0.08;
    this.port.onmessage = ({ data }) => {
      if (data === "clear") {
        this.chunks = [];
        this.size = 0;
        this.pos = 0;
        this.playing = false;
        return;
      }
      const chunk = new Int16Array(data);
      if (chunk.length) {
        this.chunks.push(chunk);
        this.size += chunk.length;
        this.idle = 0;
        if (this.maxLag && this.size > this.maxLag) {
          while (this.size > this.start * 2 && this.chunks.length > 1) this.size -= this.chunks.shift().length;
          this.pos = 0;
        }
      }
    };
    this.idle = 0;
  }
  at(i) {
    for (const c of this.chunks) {
      if (i < c.length) return c[i];
      i -= c.length;
    }
    return 0;
  }
  process(_, outputs) {
    const out = outputs[0][0];
    // Begin once enough has arrived, or when a very short reply has stopped arriving.
    this.idle += out.length / sampleRate;
    if (!this.playing && (this.size >= this.start || (this.size && this.idle > 0.1))) this.playing = true;
    if (!this.playing) return true;
    for (let n = 0; n < out.length; n++) {
      if (this.pos >= this.size) {
        this.chunks = [];
        this.size = 0;
        this.pos = 0;
        this.playing = false;
        break;
      }
      const i = Math.floor(this.pos);
      const a = this.at(i);
      const b = i + 1 < this.size ? this.at(i + 1) : a;
      out[n] = (a + (b - a) * (this.pos - i)) / 32768;
      this.pos += this.step;
      while (this.chunks.length && this.pos >= this.chunks[0].length) {
        const gone = this.chunks.shift().length;
        this.pos -= gone;
        this.size -= gone;
      }
    }
    return true;
  }
}
registerProcessor("player", Player);
