import { useEffect, useRef } from "react";
import { Html5QrcodeScanner } from "html5-qrcode";

// Camera QR scanner. Calls onScan(text) once when a code is read.
// Note: browsers only allow the camera on https or on localhost.
export default function QRScanner({ onScan }) {
  const done = useRef(false);
  const callback = useRef(onScan);
  callback.current = onScan;

  useEffect(() => {
    let scanner = null;
    // Start on the next tick: React StrictMode mounts effects twice in development,
    // and the first (immediately cancelled) mount must not create a scanner.
    const timer = setTimeout(() => {
    scanner = new Html5QrcodeScanner("qr-reader", { fps: 10, qrbox: 240 }, false);
    scanner.render(
      (text) => {
        if (done.current) return;
        done.current = true;
        scanner.clear().catch(() => {});
        callback.current(text);
      },
      () => {} // ignore "no QR found in this frame" errors
    );
    }, 0);
    return () => {
      clearTimeout(timer);
      if (scanner) scanner.clear().catch(() => {});
    };
  }, []);

  return <div id="qr-reader" style={{ maxWidth: 400 }} />;
}
