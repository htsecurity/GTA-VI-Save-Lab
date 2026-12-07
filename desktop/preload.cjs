// Sandboxed preload: the only bridge between the editor UI and the main process.
// window.saveLab = { call(method, params), chooseFile(), chooseOutput(suggested), showInFolder(path), pathForFile(file) }
// Failed calls reject with a plain object { name: 'SaveLabError', message, key, code, data: { key, values } } (key = LabError message id).
const { contextBridge, ipcRenderer, webUtils } = require('electron');

// The main process answers every channel with {ok, result} | {ok: false, error}.
async function invoke(channel, ...args) {
  const reply = await ipcRenderer.invoke(channel, ...args);
  if (!reply.ok) throw reply.error;
  return reply.result;
}

contextBridge.exposeInMainWorld('saveLab', {
  call: (method, params) => invoke('saveLab:call', String(method), params ?? {}),
  chooseFile: () => invoke('saveLab:chooseFile'),
  // Rejects with key output_exists when the chosen file already exists.
  chooseOutput: (suggested) => invoke('saveLab:chooseOutput', typeof suggested === 'string' ? suggested : ''),
  // Shows the file the last save wrote in the system's file manager; any other path is refused (show_in_folder_refused).
  showInFolder: (filePath) => invoke('saveLab:showInFolder', typeof filePath === 'string' ? filePath : ''),
  // Drag and drop: the dropped File's real path (File.path no longer exists in Electron). '' for non-file drops.
  pathForFile: (file) => webUtils.getPathForFile(file),
});
