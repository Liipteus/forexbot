// scripts/data_collector.js
/**
 * Coletor de Dados Históricos para o Projeto Ouroboros (Node.js)
 *
 * Esta ferramenta de linha de comando baixa dados históricos da Dukascopy
 * usando a biblioteca dukascopy-node e os salva em formato CSV.
 *
 * Exemplo de uso:
 * node scripts/data_collector.js --instrument XAUUSD --startdate 2023-01-01 --enddate 2023-12-31 --timeframe m1
 */

const { getHistoricalRates } = require('dukascopy-node');
const yargs = require('yargs/yargs');
const { hideBin } = require('yargs/helpers');
const { Parser } = require('json2csv');
const fs = require('fs');
const path = require('path');

async function collectData(argv) {
  const { instrument, startdate, enddate, timeframe } = argv;

  console.log(`Iniciando a coleta de dados para o instrumento: ${instrument.toUpperCase()}`);
  console.log(`Período: de ${startdate} a ${enddate}`);
  console.log(`Timeframe: ${timeframe}`);

  // Define o diretório e o nome do arquivo de saída
  const outputDir = path.join(__dirname, '../data');
  if (!fs.existsSync(outputDir)) {
    fs.mkdirSync(outputDir, { recursive: true });
  }
  const outputFilename = `${instrument.toUpperCase()}_${timeframe.toUpperCase()}_${startdate}_${enddate}.csv`;
  const outputPath = path.join(outputDir, outputFilename);

  console.log(`Os dados serão salvos em: ${outputPath}`);

  try {
    console.log('Baixando dados... Isso pode levar alguns minutos.');
    const data = await getHistoricalRates({
      instrument: instrument.toLowerCase(),
      dates: {
        from: new Date(startdate),
        to: new Date(enddate)
      },
      timeframe: timeframe.toLowerCase(),
      format: 'json'
    });

    if (!data || data.length === 0) {
      console.log('AVISO: Nenhum dado foi retornado pela API para o período solicitado.');
      return;
    }

    console.log(`Sucesso! Total de ${data.length} velas coletadas.`);

    // Formata o timestamp para um formato legível (ISO 8601)
    const formattedData = data.map(item => ({
      ...item,
      timestamp: new Date(item.timestamp).toISOString().replace('T', ' ').substring(0, 19)
    }));

    // Converte JSON para CSV
    const parser = new Parser();
    const csv = parser.parse(formattedData);

    // Salva os dados no arquivo
    fs.writeFileSync(outputPath, csv);
    console.log('Coleta de dados concluída com sucesso!');

  } catch (error) {
    console.error(`ERRO: Ocorreu uma falha durante a coleta de dados:`, error);
  }
}

function main() {
  const argv = yargs(hideBin(process.argv))
    .option('instrument', {
      alias: 'i',
      description: 'Instrumento a ser baixado (ex: XAUUSD)',
      type: 'string',
      demandOption: true
    })
    .option('startdate', {
      alias: 's',
      description: 'Data de início no formato YYYY-MM-DD',
      type: 'string',
      demandOption: true
    })
    .option('enddate', {
      alias: 'e',
      description: 'Data de fim no formato YYYY-MM-DD',
      type: 'string',
      demandOption: true
    })
    .option('timeframe', {
      alias: 't',
      description: 'Timeframe (ex: m1, h1, d1)',
      type: 'string',
      demandOption: true
    })
    .help()
    .alias('help', 'h')
    .argv;

  collectData(argv);
}

main();
