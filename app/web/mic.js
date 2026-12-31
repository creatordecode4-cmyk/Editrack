// Microphone -> 16 kHz, 16-bit mono, sent in 20 ms pieces.
class Mic extends AudioWorkletProcessor {
  constructor() {
    super();
    this.step = sampleRate / 16000;
    this.pos = 0;      // where the next output sample falls, in input samples
    this.sum = 0;      // average of the input samples behind it, to limit aliasing
    this.count = 0;
    this.out = new Int16Array(320);
    this.used = 0;
  }
  process(inputs) {
    const input = inputs[0][0];
    if (!input) return true;
    for (const sample of input) {
      this.sum += sample;
      this.count++;
      this.pos++;
      if (this.pos >= this.step) {
        this.pos -= this.step;
        const v = Math.max(-1, Math.min(1, this.sum / this.count));
        this.sum = this.count = 0;
        this.out[this.used++] = v * 32767;
        if (this.used === this.out.length) {
          this.port.postMessage(this.out.buffer.slice(0));
          this.used = 0;
        }
      }
    }
    return true;
  }
}
registerProcessor("mic", Mic);
