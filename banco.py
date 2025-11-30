import os
import pymysql
from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime

# --- CONFIGURAÇÕES DO BANCO DE DADOS ---
DB_HOST = 'localhost'
DB_USER = 'root'         # MUDAR: Seu usuário do MySQL
DB_PASSWORD = 'your_password' # MUDAR: Sua senha do MySQL
DB_NAME = 'GWM_Parking_DB' # O nome do DB que criamos no SQL

# Inicialização do Flask
app = Flask(__name__)
CORS(app) # Habilita CORS para o front-end HTML

def get_db_connection():
    """Cria e retorna uma nova conexão com o banco de dados."""
    return pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor # Retorna resultados como dicionários
    )

@app.route('/api/parking', methods=['GET'])
def get_all_parking_spots():
    """Retorna todos os registros de estacionamento ocupados."""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Seleciona todos os campos necessários para o front-end
        sql = "SELECT spot_key, vin, lane, spot_number, timestamp, date_formatted FROM parking_spots"
        cursor.execute(sql)
        spots = cursor.fetchall()
        
        return jsonify(spots), 200
    except Exception as e:
        print(f"Erro ao buscar dados: {e}")
        return jsonify({"message": "Erro interno do servidor ao buscar dados.", "error": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/api/parking', methods=['POST'])
def allocate_parking_spot():
    """Aloca um carro em uma vaga, salvando no MySQL."""
    data = request.get_json()
    spot_key = data.get('spot_key')
    vin = data.get('vin').upper()
    lane = data.get('lane')
    spot_number = data.get('spot_number')
    timestamp = data.get('timestamp')
    date_formatted = data.get('date_formatted')

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 1. Checa se a vaga já está ocupada (por spot_key)
        cursor.execute("SELECT vin FROM parking_spots WHERE spot_key = %s", (spot_key,))
        if cursor.fetchone():
            return jsonify({"message": f"Erro: A vaga {spot_key} já está ocupada."}), 409 # Conflict
            
        # 2. Checa se o VIN já está estacionado (por vin)
        cursor.execute("SELECT spot_key FROM parking_spots WHERE vin = %s", (vin,))
        if cursor.fetchone():
            return jsonify({"message": f"Erro: O VIN {vin} já está estacionado em outra vaga."}), 409 # Conflict

        # 3. Insere a nova alocação
        sql = """
            INSERT INTO parking_spots (spot_key, vin, lane, spot_number, timestamp, date_formatted)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        cursor.execute(sql, (spot_key, vin, lane, spot_number, timestamp, date_formatted))
        conn.commit()
        
        return jsonify({"message": "Alocação realizada com sucesso.", "spot_key": spot_key}), 201

    except Exception as e:
        conn.rollback()
        print(f"Erro na alocação: {e}")
        return jsonify({"message": "Erro interno do servidor durante a alocação.", "error": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/api/parking/<string:spot_key>', methods=['DELETE'])
def free_parking_spot(spot_key):
    """Libera (desaloca) uma vaga pelo spot_key."""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Busca o VIN antes de deletar (para retornar ao front-end)
        cursor.execute("SELECT vin FROM parking_spots WHERE spot_key = %s", (spot_key,))
        result = cursor.fetchone()
        
        if not result:
            return jsonify({"message": f"Erro: A vaga {spot_key} já está livre ou não existe."}), 404
        
        vin_freed = result['vin']

        # Deleta o registro
        cursor.execute("DELETE FROM parking_spots WHERE spot_key = %s", (spot_key,))
        conn.commit()
        
        return jsonify({"message": "Desalocação realizada com sucesso.", "spot_key": spot_key, "vin": vin_freed}), 200

    except Exception as e:
        conn.rollback()
        print(f"Erro na desalocação: {e}")
        return jsonify({"message": "Erro interno do servidor durante a desalocação.", "error": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/api/parking/search', methods=['GET'])
def search_car_by_vin():
    """Busca um carro por VIN (completo ou 6 dígitos)."""
    vin_query = request.args.get('vin', '').upper()
    
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if len(vin_query) == 17:
            # Busca por VIN completo
            sql = "SELECT spot_key, vin, lane, spot_number, timestamp, date_formatted FROM parking_spots WHERE vin = %s"
            cursor.execute(sql, (vin_query,))
        elif len(vin_query) == 6:
            # Busca pelos últimos 6 dígitos
            sql = "SELECT spot_key, vin, lane, spot_number, timestamp, date_formatted FROM parking_spots WHERE RIGHT(vin, 6) = %s"
            cursor.execute(sql, (vin_query,))
        else:
            return jsonify({"message": "VIN inválido. Use 17 ou 6 caracteres."}), 400

        entry = cursor.fetchone()
        
        if entry:
            return jsonify(entry), 200
        else:
            return jsonify({"message": "Carro não encontrado."}), 404

    except Exception as e:
        print(f"Erro na busca: {e}")
        return jsonify({"message": "Erro interno do servidor durante a busca.", "error": str(e)}), 500
    finally:
        if conn:
            conn.close()

if __name__ == '__main__':
    print("Iniciando o servidor Flask. Acesse http://127.0.0.1:5000")
    # Execute o servidor em modo de debug.
    # Certifique-se de que o seu MySQL está rodando antes de iniciar.
    app.run(debug=True)