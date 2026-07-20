import { useState } from 'react';

export default function Generator() {
  const [randomString, setRandomString] = useState('');
  const [copyStatus, setCopyStatus] = useState(null);
  const message = copyStatus?.value === randomString ? copyStatus.message : '';

  function generateString() {
    const pairCount = 36 ** 2;
    const limit = Math.floor(65536 / pairCount) * pairCount;
    const sample = new Uint16Array(1);
    let result = '';

    while (result.length < 10) {
      crypto.getRandomValues(sample);
      // Reject the incomplete range so each pair is equally likely.
      if (sample[0] < limit) {
        result += (sample[0] % pairCount).toString(36).padStart(2, '0');
      }
    }

    setRandomString(result);
    window.dispatchEvent(new Event('uimetric:generate-string'));
  }

  async function copyString() {
    try {
      await navigator.clipboard.writeText(randomString);
      setCopyStatus({ value: randomString, message: 'Copied to clipboard.' });
    } catch {
      setCopyStatus({ value: randomString, message: 'Select the string to copy it manually.' });
    }
  }

  return (
    <section className="generator" aria-labelledby="output-title">
      <h2 id="output-title">Random string</h2>
      <div className="output-row">
        <output className="output-value" aria-labelledby="output-title">
          {randomString || <span aria-label="No string generated">{'·'.repeat(10)}</span>}
        </output>
        <button className="copy-button" type="button" disabled={!randomString} onClick={copyString}>
          Copy
        </button>
      </div>
      <p className="output-status" role="status">{message || (!randomString && 'Generate a string to get started.')}</p>
      <button className="generate-button" type="button" onClick={generateString}>
        Generate string <span aria-hidden="true">↗</span>
      </button>
    </section>
  );
}
