CREATE DATABASE IF NOT EXISTS GWM_Parking_DB;

USE GWM_Parking_DB;

-- Tabela para armazenar os carros estacionados
CREATE TABLE IF NOT EXISTS parking_spots (
    spot_key VARCHAR(5) NOT NULL PRIMARY KEY COMMENT 'Ex: A1, B34, F15',
    vin CHAR(17) NOT NULL UNIQUE COMMENT 'O VIN limpo, 17 caracteres',
    lane CHAR(1) NOT NULL COMMENT 'Lane (A, B, C, D, E, F)',
    spot_number INT NOT NULL COMMENT 'Numero da vaga (1 a 34)',
    timestamp DATETIME NOT NULL COMMENT 'Data/Hora de alocacao (ISO format)',
    date_formatted VARCHAR(50) NOT NULL COMMENT 'Data/Hora formatada para exibicao',
    INDEX idx_vin (vin)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Verifique se as permissões de usuário estão corretas para a conexão Flask.