import React, { useState } from 'react';
import ClientList from './components/ClientList';
import ClientDetails from './components/ClientDetails';
import AddClientModal from './components/AddClientModal';
import './App.css';

function App() {
  const [isModalOpen, setIsModalOpen] = useState(false);

  return (
    <div className="app-container">
      <header className="app-header">
        <h1>Dashboard Thérapeute</h1>
        <button onClick={() => setIsModalOpen(true)}>Ajouter un client</button>
      </header>
      <main className="dashboard-layout">
        <div className="sidebar">
          <ClientList />
        </div>
        <div className="main-content">
          <ClientDetails />
        </div>
      </main>
      <AddClientModal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} />
    </div>
  );
}

export default App;