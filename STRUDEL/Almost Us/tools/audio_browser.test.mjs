import test from 'node:test';
import assert from 'node:assert/strict';
import { BrowserConnection } from './audio_browser.mjs';

class Socket extends EventTarget {
  send(message) {
    this.last = JSON.parse(message);
  }
}

test('a closing browser may disconnect before its CDP acknowledgement', async () => {
  const socket = new Socket();
  const connection = new BrowserConnection(socket);
  const closed = connection.call('Browser.close');
  socket.dispatchEvent(new Event('close'));
  assert.deepEqual(await closed, {});
  assert.equal(connection.pending.size, 0);
});

test('disconnection still rejects unfinished rendering and other commands', async () => {
  const socket = new Socket();
  const connection = new BrowserConnection(socket);
  const rendering = connection.call('Runtime.evaluate', { expression: 'render()' });
  const closing = connection.call('Browser.close');
  socket.dispatchEvent(new Event('close'));
  await assert.rejects(rendering, /connection closed while Runtime\.evaluate/);
  assert.deepEqual(await closing, {});
  assert.equal(connection.pending.size, 0);
});
