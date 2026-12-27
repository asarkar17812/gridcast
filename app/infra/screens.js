// Runs at CloudFront before each request for the website: /record is the file record.html, and / is index.html.
// Names with a dot are files and stay as they are.
function handler(event) {
  var request = event.request;
  if (request.uri === '/') request.uri = '/index.html';
  else if (!request.uri.includes('.')) request.uri = request.uri.replace(/\/$/, '') + '.html';
  return request;
}
