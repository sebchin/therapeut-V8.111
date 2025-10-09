import React from 'react';

const ClientDetails: React.FC = () => {
  // Données factices pour le moment
  const selectedClient = {
    name: 'Jean Dupont',
    civility: 'Monsieur',
    address: '123 Rue de la République, 75001 Paris',
    email: 'jean.dupont@email.com',
    phone: '01 23 45 67 89',
    notes: 'Première consultation pour anxiété généralisée.'
  };

  return (
    <div className="client-details-container">
      <h2>Détails du Client</h2>
      {selectedClient ? (
        <div>
          <h3>{selectedClient.civility} {selectedClient.name}</h3>
          <p><strong>Adresse :</strong> {selectedClient.address}</p>
          <p><strong>Email :</strong> {selectedClient.email}</p>
          <p><strong>Téléphone :</strong> {selectedClient.phone}</p>
          <p><strong>Notes :</strong> {selectedClient.notes}</p>
        </div>
      ) : (
        <p>Sélectionnez un client pour voir les détails.</p>
      )}
    </div>
  );
};

export default ClientDetails;