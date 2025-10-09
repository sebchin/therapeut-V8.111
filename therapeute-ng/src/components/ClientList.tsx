import React, { useState, useEffect } from 'react';

// Define the type for a client object for type safety
interface Client {
  id: number;
  name: string;
  // Add other client properties as needed
}

const ClientList: React.FC = () => {
  const [clients, setClients] = useState<Client[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // Call the function exposed by the preload script
    window.dbApi.getClients()
      .then(fetchedClients => {
        setClients(fetchedClients);
      })
      .catch(err => {
        console.error("Error fetching clients:", err);
        setError("Impossible de charger les clients.");
      });
  }, []); // The empty dependency array ensures this runs once when the component mounts

  if (error) {
    return <div className="error">{error}</div>;
  }

  return (
    <div className="client-list-container">
      <h2>Clients</h2>
      <ul>
        {clients.length > 0 ? (
          clients.map(client => (
            <li key={client.id}>{client.name}</li>
          ))
        ) : (
          <p>Aucun client trouvé.</p>
        )}
      </ul>
    </div>
  );
};

export default ClientList;