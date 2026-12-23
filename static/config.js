const localHosts = ["localhost", "127.0.0.1"];
window.GYANBANDHU_API_BASE_URL = localHosts.includes(window.location.hostname)
  ? window.location.origin
  : "https://gyanbandhu-public-api-varun917.onrender.com";
