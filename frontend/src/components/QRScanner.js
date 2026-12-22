import { useEffect, useRef } from "react";
import { Html5QrcodeScanner } from "html5-qrcode";
import { Html5QrcodeScannerStrings } from "html5-qrcode/esm/strings";
import { useTr } from "../i18n/LanguageContext";

// The buttons of the scanner are drawn by the library: give it our texts
const TEXTS = {
  cameraPermissionTitle: "Allow the camera", cameraPermissionRequesting: "Asking for the camera…", noCameraFound: "No camera found",
  scanButtonStartScanningText: "Start scanning", scanButtonStopScanningText: "Stop scanning", textIfCameraScanSelected: "Scan a picture instead",
  textIfFileScanSelected: "Use the camera instead", fileSelectionChooseImage: "Choose a picture", fileSelectionChooseAnother: "Choose another",
  fileSelectionNoImageSelected: "No picture chosen", dragAndDropMessage: "Or drop a picture here",
};

// Camera QR scanner. Calls onScan(text) once when a code is read.
// Note: browsers only allow the camera on https or on localhost.
export default function QRScanner({ onScan }) {
  const tr = useTr();
  const done = useRef(false);
  const callback = useRef(onScan);
  callback.current = onScan;

  useEffect(() => {
    let scanner = null;
    Object.entries(TEXTS).forEach(([name, text]) => { Html5QrcodeScannerStrings[name] = () => tr(text); });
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
  }, [tr]); // a new language draws the scanner again

  return <div id="qr-reader" style={{ maxWidth: 400 }} />;
}
