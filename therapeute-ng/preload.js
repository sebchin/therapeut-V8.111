const { contextBridge, ipcRenderer } = require('electron');
const { getClients, addClient, updateClient, deleteClient } = require('./database.cjs');

// Expose protected methods that allow the renderer process to use
// the Node.js APIs without exposing the entire 'require' function.
contextBridge.exposeInMainWorld('dbApi', {
  getClients: () => getClients(),
  addClient: (client) => addClient(client),
  updateClient: (id, client) => updateClient(id, client),
  deleteClient: (id) => deleteClient(id),
  // We can also expose ipcRenderer methods if we need more complex interactions
  // For now, direct function calls are sufficient.
});