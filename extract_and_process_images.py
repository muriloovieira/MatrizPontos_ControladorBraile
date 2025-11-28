import requests
from bs4 import BeautifulSoup
import os
from PIL import Image
import numpy as np
import json
from generate_gcode import generate_gcode_from_matrix
import unicodedata
import re

def extract_image_urls(url):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        print(f"Erro ao acessar a URL: {e}")
        return []
    soup = BeautifulSoup(response.text, 'html.parser')
    img_tags = soup.find_all('img')
    urls = []
    for img in img_tags:
        src = img.get('src')
        if src:
            if src.startswith('//'):
                src = 'https:' + src
            elif src.startswith('/'):
                src = url.rstrip('/') + src
            urls.append(src)
    return urls

def download_image(image_url, save_path):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    try:
        img_data = requests.get(image_url, headers=headers).content
        with open(save_path, 'wb') as handler:
            handler.write(img_data)
        print(f"Imagem baixada: {save_path}")
        return True
    except Exception as e:
        print(f"Erro ao baixar a imagem {image_url}: {e}")
        return False

def convert_to_grayscale_and_quantize(image_path, output_path, num_depth_levels=9, target_size=(100, 100)):
    try:
        img = Image.open(image_path)
        img = img.resize(target_size, Image.LANCZOS)
        img = img.convert('L')
    except FileNotFoundError:
        print(f"Erro: Arquivo não encontrado em {image_path}")
        return None
    except Exception as e:
        print(f"Erro ao abrir, redimensionar ou converter a imagem: {e}")
        return None
    img_array = np.array(img)
    normalized_array = img_array / 255.0
    inverted_normalized_array = 1.0 - normalized_array
    quantized_array = np.floor(inverted_normalized_array * num_depth_levels)
    quantized_array = np.clip(quantized_array, 0, num_depth_levels - 1)
    visual_output_array = (quantized_array / (num_depth_levels - 1)) * 255
    visual_output_img = Image.fromarray(visual_output_array.astype(np.uint8))
    visual_output_img.save(output_path)
    print(f"Imagem processada e salva em {output_path}")
    return quantized_array

def process_single_image_url(image_url, output_dir):
    image_name = os.path.basename(image_url).split('?')[0]
    if not image_name:
        image_name = "downloaded_image.png"
    if '.' not in image_name:
        image_name += '.png'

    download_path = os.path.join(output_dir, image_name)
    if download_image(image_url, download_path):
        quantized_matrix = convert_to_grayscale_and_quantize(download_path, os.path.join(output_dir, f"quantized_{image_name}"), 9)
        if quantized_matrix is not None:
            print(f"Matriz quantizada para {image_name} (dimensões: {quantized_matrix.shape}):")
            print(quantized_matrix[0:5, 0:5])
            json_output_path = os.path.join(output_dir, f"matrix_{image_name.replace(os.path.splitext(image_name)[1], '.json')}")
            with open(json_output_path, 'w') as f:
                json.dump(quantized_matrix.tolist(), f)
            print(f"Matriz quantizada salva em JSON: {json_output_path}")
            gcode_output_path = os.path.join(output_dir, f"gcode_{image_name.replace(os.path.splitext(image_name)[1], '.gcode')}")
            gcode_commands, log_entries = generate_gcode_from_matrix(quantized_matrix, gcode_output_path, 8)
            print(f"Primeiras 5 entradas do log de ativação para {image_name}:")
            for entry in log_entries[:5]:
                print(entry)
            return True
    return False

def extract_text_for_braille(url, output_dir):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        print(f"Erro ao acessar a URL para extração de texto: {e}")
        return False

    soup = BeautifulSoup(response.text, 'html.parser')

    # Remove scripts, styles e outros elementos não visíveis
    for script in soup(['script', 'style', 'header', 'footer', 'nav', 'form', 'noscript']):
        script.extract()

    # Extrai o texto de elementos que geralmente contêm conteúdo principal
    text_elements = soup.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'span', 'div'])
    
    extracted_text = []
    for element in text_elements:
        text = element.get_text(separator=' ', strip=True)
        if text:
            # Adiciona quebra de linha para manter alguma estrutura entre blocos
            if element.name.startswith('h') or element.name == 'p':
                extracted_text.append(text + '\n\n')
            else:
                extracted_text.append(text + '\n')

    full_text = " ".join(extracted_text)

    # Normaliza e filtra caracteres para braile
    # Remove acentos e caracteres especiais
    normalized_text = unicodedata.normalize('NFKD', full_text).encode('ascii', 'ignore').decode('utf-8')
    # Converte para minúsculas (opcional, mas comum em braile)
    normalized_text = normalized_text.lower()
    # Remove caracteres que não são letras, números, espaços ou pontuação básica
    filtered_text = re.sub(r'[^a-z0-9 .,?!\n]', '', normalized_text)
    # Remove múltiplos espaços e quebras de linha excessivas
    filtered_text = re.sub(r'\s+', ' ', filtered_text).strip()
    filtered_text = re.sub(r'\n\s*\n', '\n\n', filtered_text)

    # Salva o texto em um arquivo .txt
    text_output_path = os.path.join(output_dir, "extracted_text.txt")
    with open(text_output_path, 'w', encoding='utf-8') as f:
        f.write(filtered_text)
    print(f"Texto extraído e formatado para braile salvo em: {text_output_path}")
    return True

if __name__ == "__main__":
    output_dir = "processed_images"
    os.makedirs(output_dir, exist_ok=True)

    print("Escolha uma opção:")
    print("1. Processar imagens de uma URL de site")
    print("2. Extrair texto de uma URL de site")
    choice = input("Digite sua escolha (1 ou 2): ")

    if choice == '1':
        site_url = input("Por favor, insira a URL do site para extrair imagens: ")
        if site_url:
            print(f"Extraindo URLs de imagens de {site_url}...")
            image_urls = extract_image_urls(site_url)
            
            if image_urls:
                print(f"\nURLs de imagens encontradas em {site_url}:")
                for i, url in enumerate(image_urls):
                    print(f"{i+1}. {url}")
                
                while True:
                    try:
                        selection = input("\nDigite o número da imagem que deseja processar (ou 's' para sair): ")
                        if selection.lower() == 's':
                            print("Encerrando.")
                            break
                        
                        selected_index = int(selection) - 1
                        if 0 <= selected_index < len(image_urls):
                            selected_image_url = image_urls[selected_index]
                            print(f"Processando imagem selecionada: {selected_image_url}")
                            process_single_image_url(selected_image_url, output_dir)
                            break
                        else:
                            print("Número inválido. Por favor, digite um número da lista.")
                    except ValueError:
                        print("Entrada inválida. Por favor, digite um número ou 's'.")
            else:
                print(f"Nenhuma URL de imagem encontrada em {site_url}.")
        else:
            print("Nenhuma URL de site fornecida. Encerrando.")
    elif choice == '2':
        site_url = input("Por favor, insira a URL do site para extrair texto: ")
        if site_url:
            extract_text_for_braille(site_url, output_dir)
        else:
            print("Nenhuma URL de site fornecida. Encerrando.")
    else:
        print("Escolha inválida. Por favor, digite 1 ou 2.")
