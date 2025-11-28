import numpy as np
import os

def generate_gcode_from_matrix(quantized_matrix, output_gcode_path, max_depth_level=8):
    """
    Gera comandos G-code a partir de uma matriz de profundidade.
    Assume que a matriz é 100x100.
    Cada valor na matriz representa um nível de profundidade (0 a 8).
    O G-code gerado moverá um 'atuador' para cada posição (X, Y) e definirá a profundidade (Z).
    
    Considerações:
    - X e Y representam as coordenadas do pino na placa (0 a 99).
    - Z representa a profundidade. Mapeamos o nível de profundidade (0-8) para uma altura real.
      Vamos assumir que 0 é a profundidade mínima (pino mais baixo) e 8 é a profundidade máxima (pino mais alto).
      A escala exata de Z dependerá da calibração física do seu motor de passo e da placa.
      Por exemplo, podemos mapear 0 a 8 para 0mm a 8mm, ou 0mm a 24mm (3mm por nível).
      Para este exemplo, vamos usar uma escala simples de 0 a `max_depth_level` como Z.
    - G28: Home all axes (optional, but good practice for CNC).
    - G0: Rapid positioning (non-linear move).
    - G1: Linear interpolation (controlled move).
    """
    
    rows, cols = quantized_matrix.shape
    
    if rows != 100 or cols != 100:
        print(f"Aviso: A matriz não é 100x100. Dimensões atuais: {rows}x{cols}")

    gcode_commands = []
    log_entries = [] # Lista para armazenar as entradas do log
    
    # Início do G-code: Configurações iniciais (ex: home, unidades)
    gcode_commands.append("G21 ; Set units to millimeters")
    gcode_commands.append("G90 ; Set absolute positioning")
    gcode_commands.append("G28 ; Home all axes (X, Y, Z)") # Assume que o sistema tem um ponto de home
    
    # Iterar sobre a matriz para gerar comandos para cada pino
    for y in range(rows): # Y-axis
        for x in range(cols): # X-axis
            depth_level = quantized_matrix[y, x]
            
            # Mapear o nível de profundidade para um valor Z. 
            # "o tom mais escuro seja o mais 'perto' e o tom mas 'claro' o mais distante."
            # E nossa quantização já mapeia escuro para níveis mais altos (0-8).
            # Então, o valor do nível de profundidade pode ser diretamente o valor Z.
            z_value = depth_level
            
            # Comando G-code para mover para a posição (X, Y) e definir a profundidade Z
            gcode_commands.append(f"G0 X{x} Y{y}") # Move para a posição do pino
            gcode_commands.append(f"G1 Z{z_value}") # Ajusta a profundidade do pino
            
            # Adicionar entrada ao log
            log_entries.append(f"Posicao (X={x}, Y={y}): Ativar bobina para Nivel de Profundidade {int(depth_level)}")
            
    # Fim do G-code: Retornar para a posição inicial ou home
    gcode_commands.append("G0 Z0 ; Retorna Z para a posição mais baixa (distante)")
    gcode_commands.append("G0 X0 Y0 ; Retorna para a origem X, Y")
    gcode_commands.append("G28 ; Home all axes again (optional)")

    # Salvar o G-code em um arquivo
    with open(output_gcode_path, "w") as f:
        for command in gcode_commands:
            f.write(command + "\n")
            
    print(f"G-code gerado e salvo em: {output_gcode_path}")

    # Salvar o log de ativação de bobinas em um arquivo separado
    log_output_path = output_gcode_path.replace(".gcode", ".log")
    with open(log_output_path, "w") as f:
        for entry in log_entries:
            f.write(entry + "\n")
    print(f"Log de ativação de bobinas salvo em: {log_output_path}")

    return gcode_commands, log_entries

if __name__ == "__main__":
    # Exemplo de uso:
    # Criar uma matriz de teste (simulando uma imagem 100x100)
    test_matrix = np.zeros((100, 100), dtype=int)
    
    # Desenhar um quadrado no centro com profundidade 5
    test_matrix[25:75, 25:75] = 5
    
    # Desenhar um círculo com profundidade 8
    center_x, center_y = 50, 50
    radius = 20
    for y in range(100):
        for x in range(100):
            if (x - center_x)**2 + (y - center_y)**2 < radius**2:
                test_matrix[y, x] = 8

    output_file = "test_image.gcode"
    gcode, log = generate_gcode_from_matrix(test_matrix, output_file, 8)
    
    print("\nPrimeiras 10 linhas do G-code gerado:")
    for i, line in enumerate(gcode):
        if i >= 10:
            break
        print(line)

    print("\nPrimeiras 10 linhas do Log de Ativação de Bobinas:")
    for i, line in enumerate(log):
        if i >= 10:
            break
        print(line)

    print("\nÚltimas 5 linhas do G-code gerado:")
    for line in gcode[-5:]:
        print(line)

    print("\nÚltimas 5 linhas do Log de Ativação de Bobinas:")
    for line in log[-5:]:
        print(line)

    # Para testar com uma imagem real processada:
    # Certifique-se de ter executado extract_and_process_images.py primeiro
    # e que um arquivo _matrix.txt foi gerado.
    # from verify_matrix_representation import save_matrix_to_file # Apenas para referência, não necessário aqui
    
    # Exemplo de como carregar uma matriz salva:
    # try:
    #     loaded_matrix = np.loadtxt("processed_images/image_0_matrix.txt", delimiter=",", dtype=int)
    #     print(f"\nMatriz carregada com sucesso. Dimensões: {loaded_matrix.shape}")
    #     generate_gcode_from_matrix(loaded_matrix, "image_0_from_loaded_matrix.gcode", 8)
    # except FileNotFoundError:
    #     print("\nNenhuma matriz salva encontrada para teste. Execute extract_and_process_images.py e verify_matrix_representation.py primeiro.")