const MATRIX_SIZE = 100;
const matrixContainer = document.getElementById("matrix-container");

// Initialize the matrix display with empty cells
for (let i = 0; i < MATRIX_SIZE * MATRIX_SIZE; i++) {
    const cell = document.createElement("div");
    cell.classList.add("cell");
    matrixContainer.appendChild(cell);
}

function renderMatrix(matrix) {
    const cells = matrixContainer.children;
    for (let y = 0; y < MATRIX_SIZE; y++) {
        for (let x = 0; x < MATRIX_SIZE; x++) {
            const cellIndex = y * MATRIX_SIZE + x;
            const cell = cells[cellIndex];
            const depthLevel = matrix[y][x];
            
            // Remove previous level classes
            cell.className = "cell"; 
            // Add new level class
            cell.classList.add(`level-${depthLevel}`);
        }
    }
}

async function loadMatrixFromFile() {
    const input = document.getElementById("matrixFileInput");
    const file = input.files[0];

    if (file) {
        const reader = new FileReader();
        reader.onload = async (e) => {
            try {
                const matrixData = JSON.parse(e.target.result);
                if (Array.isArray(matrixData) && matrixData.length === MATRIX_SIZE && matrixData.every(row => Array.isArray(row) && row.length === MATRIX_SIZE)) {
                    renderMatrix(matrixData);
                    console.log("Matriz carregada e renderizada com sucesso!");
                } else {
                    alert("Formato de matriz inválido. Esperado uma matriz 100x100.");
                }
            } catch (error) {
                alert("Erro ao parsear o arquivo JSON: " + error.message);
                console.error("Erro ao parsear JSON:", error);
            }
        };
        reader.readAsText(file);
    } else {
        alert("Por favor, selecione um arquivo de matriz (.json).");
    }
}