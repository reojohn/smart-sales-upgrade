// SmartSales CRA 5 local launcher. Remove when migrating to Vite in Phase 5.
// CRA passes an undefined allowedHost when HOST is a specific loopback IP.
// Supply the missing hostname without disabling webpack-dev-server host checks,
// changing the API proxy, or modifying any installed node_modules files.
'use strict';
const { createRequire } = require('node:module');
process.env.NODE_ENV = 'development';
process.env.BABEL_ENV = 'development';
process.env.HOST = '127.0.0.1';
process.env.PORT = '3000';
process.env.BROWSER = 'none';
process.env.HTTPS = 'false';
process.env.DANGEROUSLY_DISABLE_HOST_CHECK = 'false';

const cra = createRequire(require.resolve('react-scripts/package.json'));
const version = cra('./package.json').version;
if (version !== '5.0.1') {
  throw new Error('SmartSales local launcher expects react-scripts 5.0.1; review before upgrading.');
}
const utils = cra('react-dev-utils/WebpackDevServerUtils');
const prepareUrls = utils.prepareUrls;
utils.prepareUrls = function (protocol, host, port, pathname) {
  const urls = prepareUrls(protocol, host, port, pathname);
  if (host === '127.0.0.1' && !urls.lanUrlForConfig) {
    return { ...urls, lanUrlForConfig: 'localhost' };
  }
  return urls;
};

if (process.argv.includes('--check')) {
  const urls = utils.prepareUrls('http', '127.0.0.1', 3000);
  const createConfig = cra('./config/webpackDevServer.config');
  const proxy = utils.prepareProxy('http://127.0.0.1:5000', require('node:path').resolve('public'), '/');
  const config = createConfig(proxy, urls.lanUrlForConfig);
  const assert = require('node:assert/strict');
  assert.equal(config.host, '127.0.0.1');
  assert.deepEqual(config.allowedHosts, ['localhost']);
  assert.equal(config.proxy[0].target, 'http://127.0.0.1:5000');
  console.log('PASS: loopback host, allowedHosts and backend proxy.');
} else {
  cra('./scripts/start.js');
}
