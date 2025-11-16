import json
import time
import psutil
import os
import logging
from typing import Optional, Callable, Any
from datetime import datetime
import tracemalloc
import platform
from de_utils import urllib3_client as http_client
import sys

class BenchmarkBase:
    """
    Classe base para benchmarking de execução de código.
    
    Monitora:
    - Tempo total de execução
    - Uso de memória RAM (atual e pico)
    - Informações do processador
    - Informações do ambiente/sistema
    """
    
    def __init__(self, log_level: int = logging.INFO, log_file: Optional[str] = None):
        """
        Inicializa a classe de benchmark.
        
        Args:
            log_level: Nível de log (default: logging.INFO)
            log_file: Caminho para arquivo de log (opcional)
        """
        self.logger = self._setup_logger(log_level, log_file)
        self.start_time = None
        self.end_time = None
        self.process = psutil.Process(os.getpid())
        
    def _setup_logger(self, log_level: int, log_file: Optional[str]) -> logging.Logger:
        """Configura o logger para benchmarking."""
        logger = logging.getLogger('BenchmarkBase')
        logger.setLevel(log_level)
        
        # Formato detalhado de log
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Handler para console
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
        # Handler para arquivo (opcional)
        if log_file:
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        
        return logger
    
    def log_system_info(self):
        """Registra informações detalhadas do sistema."""
        self.logger.info("=" * 80)
        self.logger.info("INFORMAÇÕES DO AMBIENTE E SISTEMA")
        self.logger.info("=" * 80)
        
        # Informações do Sistema Operacional
        self.logger.info(f"Sistema Operacional: {platform.system()} {platform.release()}")
        self.logger.info(f"Versão: {platform.version()}")
        self.logger.info(f"Arquitetura: {platform.machine()}")
        self.logger.info(f"Hostname: {platform.node()}")
        
        # Informações do Processador
        self.logger.info("-" * 80)
        self.logger.info("PROCESSADOR")
        self.logger.info("-" * 80)
        self.logger.info(f"Processador: {platform.processor()}")
        self.logger.info(f"Núcleos Físicos: {psutil.cpu_count(logical=False)}")
        self.logger.info(f"Núcleos Lógicos: {psutil.cpu_count(logical=True)}")
        cpu_freq = psutil.cpu_freq()
        if cpu_freq:
            self.logger.info(f"Frequência Atual: {cpu_freq.current:.2f} MHz")
            self.logger.info(f"Frequência Mínima: {cpu_freq.min:.2f} MHz")
            self.logger.info(f"Frequência Máxima: {cpu_freq.max:.2f} MHz")
        
        # Informações de Memória
        self.logger.info("-" * 80)
        self.logger.info("MEMÓRIA RAM")
        self.logger.info("-" * 80)
        memory = psutil.virtual_memory()
        self.logger.info(f"Total: {self._format_bytes(memory.total)}")
        self.logger.info(f"Disponível: {self._format_bytes(memory.available)}")
        self.logger.info(f"Usada: {self._format_bytes(memory.used)} ({memory.percent}%)")
        self.logger.info(f"Livre: {self._format_bytes(memory.free)}")
        
        # Informações de Disco
        self.logger.info("-" * 80)
        self.logger.info("ARMAZENAMENTO")
        self.logger.info("-" * 80)
        disk = psutil.disk_usage('/')
        self.logger.info(f"Total: {self._format_bytes(disk.total)}")
        self.logger.info(f"Usado: {self._format_bytes(disk.used)} ({disk.percent}%)")
        self.logger.info(f"Livre: {self._format_bytes(disk.free)}")
        
        # Informações do Python
        self.logger.info("-" * 80)
        self.logger.info("PYTHON")
        self.logger.info("-" * 80)
        self.logger.info(f"Versão: {platform.python_version()}")
        self.logger.info(f"Implementação: {platform.python_implementation()}")
        self.logger.info(f"Compilador: {platform.python_compiler()}")
        
        self.logger.info("=" * 80)
    
    def _format_bytes(self, bytes_value: int) -> str:
        """Formata bytes para uma unidade legível."""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_value < 1024.0:
                return f"{bytes_value:.2f} {unit}"
            bytes_value /= 1024.0
        return f"{bytes_value:.2f} PB"
    
    def start_benchmark(self):
        """Inicia o benchmarking."""
        self.logger.info("=" * 80)
        self.logger.info("INICIANDO BENCHMARK")
        self.logger.info("=" * 80)
        self.start_time = time.time()
        
        # Inicia rastreamento de memória
        tracemalloc.start()
        
        # Memória no início
        memory_info = self.process.memory_info()
        self.logger.info(f"Memória RSS Inicial: {self._format_bytes(memory_info.rss)}")
        self.logger.info(f"Memória VMS Inicial: {self._format_bytes(memory_info.vms)}")
        self.logger.info(f"Timestamp Início: {datetime.fromtimestamp(self.start_time)}")
        self.logger.info("-" * 80)
    
    def end_benchmark(self):
        """Finaliza o benchmarking e exibe resultados."""
        self.end_time = time.time()
        
        # Captura uso de memória
        current_memory, peak_memory = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        
        # Informações finais do processo
        memory_info = self.process.memory_info()
        cpu_percent = self.process.cpu_percent(interval=0.1)
        
        self.logger.info("=" * 80)
        self.logger.info("RESULTADOS DO BENCHMARK")
        self.logger.info("=" * 80)
        
        # Tempo de execução
        execution_time = self.end_time - self.start_time
        self.logger.info(f"Timestamp Fim: {datetime.fromtimestamp(self.end_time)}")
        self.logger.info(f"Tempo Total de Execução: {execution_time:.4f} segundos ({execution_time/60:.2f} minutos)")
        
        # Uso de CPU
        self.logger.info("-" * 80)
        self.logger.info(f"Uso de CPU do Processo: {cpu_percent}%")
        self.logger.info(f"Uso Geral de CPU: {psutil.cpu_percent(interval=0.1)}%")
        
        # Uso de Memória
        self.logger.info("-" * 80)
        self.logger.info("USO DE MEMÓRIA")
        self.logger.info("-" * 80)
        self.logger.info(f"Memória RSS Final: {self._format_bytes(memory_info.rss)}")
        self.logger.info(f"Memória VMS Final: {self._format_bytes(memory_info.vms)}")
        self.logger.info(f"Memória Atual (tracemalloc): {self._format_bytes(current_memory)}")
        self.logger.info(f"Pico de Memória (tracemalloc): {self._format_bytes(peak_memory)}")
        
        # Memória do Sistema
        system_memory = psutil.virtual_memory()
        self.logger.info(f"Memória do Sistema Disponível: {self._format_bytes(system_memory.available)}")
        self.logger.info(f"Memória do Sistema Usada: {system_memory.percent}%")
        
        self.logger.info("=" * 80)
        
        return {
            'execution_time': execution_time,
            'cpu_percent': cpu_percent,
            'memory_rss': memory_info.rss,
            'memory_vms': memory_info.vms,
            'memory_current': current_memory,
            'memory_peak': peak_memory,
            'system_memory_percent': system_memory.percent
        }
    
    def run_benchmark(self, func: Callable, *args, **kwargs) -> tuple[Any, dict]:
        """
        Executa uma função com benchmarking completo.
        
        Args:
            func: Função a ser executada
            *args: Argumentos posicionais da função
            **kwargs: Argumentos nomeados da função
            
        Returns:
            Tupla com (resultado da função, métricas de benchmark)
        """
        self.log_system_info()
        self.start_benchmark()
        
        try:
            result = func(*args, **kwargs)
            metrics = self.end_benchmark()
            return result, metrics
        except Exception as e:
            self.logger.error(f"Erro durante execução: {str(e)}")
            self.logger.error(f"Traceback: {e.__class__.__name__}")
            self.end_benchmark()
            raise

def get_data_de():
    STATIC_BASE_URL = 'https://api.openbrewerydb.org'
    client_request = http_client.Urllib3ClientRequest(
        base_url=STATIC_BASE_URL,
        urllib3_timeout_connect=10,
        urllib3_timeout_read=300
    )
    metadata_return = client_request.request(
        endpoint='/v1/breweries/meta',
        method_type='GET',
        params={
            '_t': int(time.time() * 1000)  # Cache-busting: timestamp em milissegundos
        },
        max_retries=3,
        wait_time=2,
        raise_on_error=True
    )

    metadata = None
    if metadata_return.status > 199 and metadata_return.status < 300:
        metadata = metadata_return.json()

    if metadata is None:
        raise Exception("Failed to fetch metadata from API")
    
    #print("Metadata:", json.dumps(metadata, indent=2))
    #sys.exist(0)
    TOTAL_ELEMENTS = metadata.get('total', 0)
    PER_PAGE = 200
    PAGE = 1
    TOTAL_PAGES = (TOTAL_ELEMENTS // PER_PAGE) + (1 if TOTAL_ELEMENTS % PER_PAGE > 0 else 0)
    all_data = []

    while PAGE <= TOTAL_PAGES:
        print(f"Fetching page {PAGE} of {TOTAL_PAGES}...")
        response = client_request.request(
            endpoint=f'/v1/breweries',
            method_type='GET',
            params={
                'page': PAGE,
                'per_page': PER_PAGE,
                '_t': int(time.time() * 1000)  # Cache-busting: timestamp em milissegundos
            },
            max_retries=3,
            wait_time=2,
            raise_on_error=True
        )

        if response.status > 199 and response.status < 300:
            page_data = response.json()
            #print(page_data)
            all_data.extend(page_data)
            print(f"Fetched page {PAGE}/{TOTAL_PAGES} with {len(page_data)} records.")
        else:
            print(f"Failed to fetch page {PAGE}. Status code: {response.status}")

        PAGE += 1

    print(f"Total records fetched: {len(all_data)}")
    return None

        



def main():
    """Exemplo de uso da classe BenchmarkBase."""
    
    # Criar instância do benchmark
    benchmark = BenchmarkBase(
        log_level=logging.INFO,
        log_file='http_test_de_benchmark_results.log'
    )
    
    # Executar com benchmark
    resultado, metricas = benchmark.run_benchmark(get_data_de)
    
    print(f"\nResultado do processamento: {resultado}")
    print(f"\nMétricas:")
    print(f"  - Tempo: {metricas['execution_time']:.4f}s")
    print(f"  - Pico de Memória: {metricas['memory_peak'] / 1024 / 1024:.2f} MB")


if __name__ == '__main__':
    main()
