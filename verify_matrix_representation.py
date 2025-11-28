import numpy as np
from PIL import Image
import matplotlib.pyplot as plt
import os
import json

def verify_matrix_representation(image_path, quantized_matrix, num_depth_levels=9):
    """
    Verifica se a matriz quantizada representa corretamente a imagem original em tons de cinza.
    Cria visualizações lado a lado para comparação.
    """
    try:
        # Carrega a imagem original e converte para tons de cinza
        original_img = Image.open(image_path)
        original_img = original_img.resize((100, 100), Image.LANCZOS)
        original_grayscale = original_img.convert("L")
        original_array = np.array(original_grayscale)
        
        # Reconstrói a imagem a partir da matriz quantizada
        # Inverte o processo de quantização para visualização
        reconstructed_array = (quantized_matrix / (num_depth_levels - 1)) * 255
        reconstructed_img = Image.fromarray(reconstructed_array.astype(np.uint8))
        
        # Cria visualização comparativa
        fig, axes = plt.subplots(1, 3, figsize=(15, 5))
        
        # Imagem original em tons de cinza
        axes[0].imshow(original_array, cmap="gray", vmin=0, vmax=255)
        axes[0].set_title("Imagem Original (Tons de Cinza)")
        axes[0].axis("off")
        
        # Matriz quantizada visualizada
        axes[1].imshow(quantized_matrix, cmap="viridis", vmin=0, vmax=num_depth_levels-1)
        axes[1].set_title(f"Matriz de Profundidade ({num_depth_levels} níveis)")
        axes[1].axis("off")
        
        # Imagem reconstruída a partir da matriz
        axes[2].imshow(reconstructed_array, cmap="gray", vmin=0, vmax=255)
        axes[2].set_title("Imagem Reconstruída da Matriz")
        axes[2].axis("off")
        
        # Adiciona barra de cores para a matriz de profundidade
        cbar = plt.colorbar(axes[1].images[0], ax=axes[1], shrink=0.6)
        cbar.set_label("Nível de Profundidade")
        
        plt.tight_layout()
        
        # Salva a comparação
        comparison_path = os.path.join(os.path.dirname(image_path), f"comparison_{os.path.basename(image_path)}")
        comparison_path = comparison_path.replace(".png", ".png") # Ensure .png extension
        plt.savefig(comparison_path, dpi=150, bbox_inches="tight")
        plt.close()
        
        print(f"Comparação visual salva em: {comparison_path}")
        
        # Calcula estatísticas para verificação
        print("\n=== VERIFICAÇÃO DA REPRESENTAÇÃO ===")
        print(f"Dimensões da matriz: {quantized_matrix.shape}")
        print(f"Valores únicos na matriz: {np.unique(quantized_matrix)}")
        print(f"Valor mínimo: {np.min(quantized_matrix)}")
        print(f"Valor máximo: {np.max(quantized_matrix)}")
        print(f"Valor médio: {np.mean(quantized_matrix):.2f}")
        
        # Verifica se a distribuição faz sentido
        hist, bins = np.histogram(quantized_matrix, bins=num_depth_levels)
        print(f"\nDistribuição dos níveis de profundidade:")
        for i, count in enumerate(hist):
            percentage = (count / quantized_matrix.size) * 100
            print(f"Nível {i}: {count} pixels ({percentage:.1f}%)")
        
        # Verifica correlação entre original e quantizada
        # Normaliza ambas para comparação
        original_normalized = original_array / 255.0
        quantized_normalized = quantized_matrix / (num_depth_levels - 1)
        
        # Como a matriz é invertida (escuro = alto), precisamos inverter para comparar
        quantized_inverted = 1.0 - quantized_normalized
        
        correlation = np.corrcoef(original_normalized.flatten(), quantized_inverted.flatten())[0, 1]
        print(f"\nCorrelação entre imagem original e matriz quantizada: {correlation:.3f}")
        
        if correlation > 0.8:
            print("✓ Excelente representação da imagem original!")
        elif correlation > 0.6:
            print("✓ Boa representação da imagem original.")
        elif correlation > 0.4:
            print("⚠ Representação moderada da imagem original.")
        else:
            print("✗ Representação fraca da imagem original.")
        
        return True
        
    except Exception as e:
        print(f"Erro na verificação: {e}")
        return False

def save_matrix_to_file(matrix, filename):
    """
    Salva a matriz em um arquivo de texto para inspeção detalhada.
    """
    np.savetxt(filename, matrix, fmt="%d", delimiter=",")
    print(f"Matriz salva em: {filename}")

if __name__ == "__main__":
    processed_dir = "processed_images"
    
    if os.path.exists(processed_dir):
        # Encontra todos os arquivos JSON de matrizes e suas imagens originais correspondentes
        json_files = [f for f in os.listdir(processed_dir) if f.startswith("matrix_") and f.endswith(".json")]
        
        if not json_files:
            print(f"Nenhum arquivo JSON de matriz encontrado em {processed_dir}. Execute extract_and_process_images.py primeiro.")
        
        for json_file in json_files:
            json_path = os.path.join(processed_dir, json_file)
            
            # Deriva o nome da imagem original a partir do nome do arquivo JSON
            # Ex: matrix_250px-Aerial_view_of_Istanbul_19_March_1918.json -> 250px-Aerial_view_of_Istanbul_19_March_1918.png
            # Precisamos garantir que o nome do arquivo da imagem original seja exatamente o que foi salvo.
            # O nome da imagem original é o nome do arquivo JSON sem 'matrix_' e com a extensão .png
            base_name_without_matrix_prefix = json_file[len("matrix_"):]
            original_image_name = base_name_without_matrix_prefix.replace(".json", ".png")
            original_image_path = os.path.join(processed_dir, original_image_name)
            
            if not os.path.exists(original_image_path):
                print(f"Aviso: Imagem original {original_image_name} não encontrada para {json_file}. Pulando.")
                continue

            try:
                with open(json_path, "r") as f:
                    quantized_matrix_list = json.load(f)
                quantized_matrix = np.array(quantized_matrix_list)
                
                print(f"\n{'='*50}")
                print(f"VERIFICANDO: {original_image_name}")
                print(f"{'='*50}")
                
                # Verifica a representação
                verify_matrix_representation(original_image_path, quantized_matrix, 9)
                
            except Exception as e:
                print(f"Erro ao processar {json_file}: {e}")
    else:
        print(f"Diretório {processed_dir} não encontrado. Execute primeiro o script extract_and_process_images.py")
