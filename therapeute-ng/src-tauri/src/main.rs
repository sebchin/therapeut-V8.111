// Prevents additional console window on Windows in release, DO NOT REMOVE!!
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

// Declare the database module
mod database;

fn main() {
    // Initialize the database at startup
    if let Err(e) = database::initialize_database() {
        // In a real app, this should be handled gracefully,
        // maybe by showing an error dialog to the user.
        eprintln!("Error initializing the database: {}", e);
        // Depending on the severity, you might want to exit.
        std::process::exit(1);
    }

    tauri::Builder::default()
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}