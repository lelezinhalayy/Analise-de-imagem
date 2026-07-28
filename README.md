# Análise Avançada de Imagens e Texto com IA na AWS

Projeto em Python para o desafio da DIO **“Análise Avançada de Imagens e Texto com IA na AWS”**. A aplicação de terminal envia uma imagem ao Amazon Textract, extrai texto e dados estruturados, mostra o resultado no terminal e grava os artefatos para consulta posterior.

## Objetivo

Demonstrar o uso prático do Amazon Textract para processar documentos em PNG, JPG e JPEG, usando dois modos de análise:

- `detect_document_text`: extração de texto e linhas.
- `analyze_document`: extração de texto, pares de formulário e tabelas.

## Tecnologias utilizadas

- Python 3.11 ou superior
- Amazon Textract
- AWS CLI
- boto3
- botocore

## Arquitetura do fluxo

```mermaid
flowchart LR
    U[Usuário] --> A[Aplicação Python]
    A --> T[Amazon Textract]
    T --> R[Resposta JSON]
    R --> P[Parser]
    P --> J[Arquivo JSON]
    P --> X[Arquivo TXT]
```

O arquivo é validado localmente antes da chamada à AWS. A resposta completa do Textract é preservada em JSON, enquanto o parser cria um TXT legível com linhas e, no modo avançado, formulários e tabelas.

## Estrutura de pastas

```text
aws-textract-document-analysis/
├── main.py
├── textract_service.py
├── document_parser.py
├── config.py
├── requirements.txt
├── .gitignore
├── README.md
├── documents/
│   └── .gitkeep
├── results/
│   └── .gitkeep
└── screenshots/
    └── .gitkeep
```

- `main.py`: recebe argumentos, valida o documento, executa o fluxo e exibe o resultado.
- `textract_service.py`: configura o cliente boto3, chama o Textract e converte erros da AWS em mensagens claras.
- `document_parser.py`: extrai linhas, pares chave-valor e tabelas; também gera os arquivos de saída.
- `config.py`: concentra região padrão, extensões aceitas e diretórios do projeto.
- `documents/`: local sugerido para as imagens de entrada.
- `results/`: destino automático dos JSON e TXT gerados.
- `screenshots/`: local destinado aos prints reais para documentação do desafio.

## Pré-requisitos

Antes de executar, tenha:

- Python 3.11 ou superior instalado.
- Uma conta AWS ativa.
- AWS CLI versão 2 instalada e configurada.
- Uma identidade IAM com permissão para usar o Amazon Textract.
- Uma imagem PNG, JPG ou JPEG.

## Como criar uma conta AWS

1. Acesse [AWS Free Tier](https://aws.amazon.com/free/).
2. Selecione **Criar uma conta da AWS** e conclua o cadastro.
3. Ative autenticação multifator na conta raiz.
4. Crie um usuário ou role IAM para o uso diário; não use a conta raiz para executar aplicações.

O Textract pode gerar cobranças conforme o tipo e o volume de páginas processadas. Consulte os preços da AWS antes de utilizar documentos em produção.

## Como configurar o AWS CLI e as credenciais

Instale o AWS CLI conforme a documentação oficial e valide a instalação:

```bash
aws --version
```

Configure o perfil padrão de forma interativa:

```bash
aws configure
```

O comando solicita Access Key ID, Secret Access Key, região padrão e formato de saída. Essas credenciais são gravadas pelo AWS CLI no perfil local e não devem ser copiadas para o código ou para o repositório.

Confira se a identidade foi carregada corretamente:

```bash
aws sts get-caller-identity
```

Também é possível usar variáveis de ambiente ou um perfil nomeado já configurado no AWS CLI. Para um perfil nomeado, execute a aplicação com `--profile nome-do-perfil`.

## Permissão IAM mínima para o Textract

Anexe à identidade IAM usada pela aplicação uma política com as duas ações necessárias:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "textract:DetectDocumentText",
        "textract:AnalyzeDocument"
      ],
      "Resource": "*"
    }
  ]
}
```

O `Resource` deve ser `"*"` nessas ações porque o Amazon Textract exige esse formato para `textract:DetectDocumentText` e `textract:AnalyzeDocument`.

## Ambiente virtual

No diretório do projeto, crie o ambiente virtual.

Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Windows Prompt de Comando:

```bat
py -3.11 -m venv .venv
.venv\Scripts\activate.bat
```

Linux e macOS:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

## Instalação das dependências

Com o ambiente virtual ativo, instale as dependências:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Como executar

Coloque uma imagem em `documents/` ou informe o caminho para qualquer imagem local válida.

Extração de texto e linhas:

```bash
python main.py documents/documento.png --mode text
```

Análise de texto, formulários e tabelas:

```bash
python main.py documents/documento.png --mode analyze
```

Definição explícita de região:

```bash
python main.py documents/documento.png --mode text --region us-east-1
```

Uso de um perfil AWS CLI nomeado:

```bash
python main.py documents/documento.png --mode analyze --profile meu-perfil
```

A região informada por `--region` tem prioridade. Sem essa opção, a aplicação usa `AWS_REGION`, depois `AWS_DEFAULT_REGION` e, por fim, `us-east-1`.

## Exemplos de saída

Após uma execução bem-sucedida, a aplicação exibe o arquivo processado, a operação executada, a quantidade de blocos `LINE`, o conteúdo extraído e os dois caminhos de saída. O formato é:

```text
Arquivo processado: caminho-absoluto-da-imagem
Tipo de análise executada: detect_document_text
Quantidade de linhas encontradas: quantidade-retornada-pelo-textract
Texto extraído:
conteúdo-extraído-do-documento
Resposta JSON salva em: caminho-para-results/arquivo_textract.json
Texto extraído salvo em: caminho-para-results/arquivo_textract.txt
```

Os nomes dos arquivos incluem o nome original do documento e data/hora com microssegundos. Isso evita sobrescrita entre execuções.

## Modos de análise

### `detect_document_text`

Usa a operação `DetectDocumentText` do Amazon Textract. É indicada para OCR de documentos simples quando o objetivo principal é obter palavras e linhas. O TXT contém a seção `TEXTO EXTRAÍDO` com os blocos `LINE` retornados pelo serviço.

### `analyze_document`

Usa a operação `AnalyzeDocument` com os recursos `FORMS` e `TABLES`. Além das linhas, o parser identifica blocos de chave e valor de formulários e transforma as células de cada tabela em linhas separadas por `|` no TXT. É indicada para documentos como formulários, notas e relatórios tabulares.

## Arquivos gerados

Cada execução cria automaticamente `results/`, se necessário, e grava:

- `nome_documento_datahora_textract.json`: resposta completa e sem alteração retornada pela AWS.
- `nome_documento_datahora_textract.txt`: versão legível do conteúdo extraído; no modo `analyze`, inclui as seções de formulários e tabelas.

Os arquivos de resultado são ignorados pelo Git para evitar o versionamento de dados processados. Apenas `results/.gitkeep` permanece no repositório.

## Prints para a entrega

Adicione em `screenshots/` capturas reais feitas após a sua execução. Recomenda-se registrar:

- O terminal executando o modo `text` com sucesso.
- O terminal executando o modo `analyze` com sucesso.
- Os arquivos JSON e TXT criados em `results/`.
- Um exemplo de formulário ou tabela identificado pelo modo `analyze`.

Insira depois esses prints nesta seção do README com links relativos para os arquivos que você realmente gerar. Isso mantém a documentação fiel à execução realizada na sua conta AWS.

## Tratamento de erros

A aplicação informa mensagens específicas para arquivo inexistente, formato não suportado, credenciais ausentes, permissão insuficiente no Textract, região inválida e falhas de comunicação com a AWS. Em caso de erro, nenhum resultado parcial é apresentado como se fosse uma análise válida.

## Principais aprendizados

- Configuração segura de credenciais AWS fora do código-fonte.
- Integração de aplicações Python com serviços AWS por meio do boto3.
- Diferença entre OCR de linhas e análise estruturada de documentos.
- Interpretação dos blocos e relacionamentos retornados pelo Amazon Textract.
- Organização de resultados rastreáveis com nomes únicos.

## Possibilidades de melhoria

- Aceitar documentos PDF usando o fluxo assíncrono do Textract com Amazon S3.
- Exportar tabelas para CSV ou XLSX.
- Incluir níveis de confiança em cada linha, campo e célula.
- Adicionar suporte a consultas com `QUERIES`.
- Criar uma interface web ou API REST.
- Implementar testes unitários com respostas locais gravadas, sem chamadas reais à AWS.

## Segurança

Nunca publique Access Key, Secret Access Key, tokens de sessão ou arquivos de credenciais AWS no GitHub. O projeto não contém credenciais e usa exclusivamente a cadeia de credenciais padrão do boto3: AWS CLI, variáveis de ambiente ou perfil AWS configurado localmente.

## Conclusão

Este projeto apresenta um fluxo completo, executável pelo terminal e pronto para versionamento no GitHub. Ele demonstra como usar o Amazon Textract para transformar imagens de documentos em texto pesquisável e dados estruturados, preservando tanto a resposta original da AWS quanto uma saída textual pronta para leitura.
