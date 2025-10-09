// This file is used to declare the types for the APIs exposed via the preload script.

export interface IDbApi {
  getClients: () => Promise<any[]>;
  addClient: (client: any) => Promise<number>;
  updateClient: (id: number, client: any) => Promise<number>;
  deleteClient: (id: number) => Promise<number>;
}

declare global {
  interface Window {
    dbApi: IDbApi;
  }
}