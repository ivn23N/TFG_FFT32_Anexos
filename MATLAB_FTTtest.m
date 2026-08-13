clc;
clear;

%TESTBENCH DE VIVADO

DATA_WIDTH      = 32;
HALF_WIDTH      = DATA_WIDTH / 2;       % 16 bits RE + 16 bits IM

FRAC_DATA_WIDTH = 8;                    % Datos Q8.8
DATA_SCALE      = 2^FRAC_DATA_WIDTH;    % 32

N_POINTS        = 32;
NUM_ETAPAS      = log2(N_POINTS);       % 5 etapas radix-2 para 32 puntos
NUM_DIVISIONES  = NUM_ETAPAS - 1;       % 4 etapas dividen entre 2


% ENTRADA RAW Q8.8, EXACTAMENTE IGUAL QUE EN VIVADO
% Cada entero representa: valor decimal = valor RAW / 256

X_RE = [
     1239,  1355,   744,   474, ...
      738,   669,   480,   486, ...
     1202,  1581,  1099,   530, ...
      268,   289,  -206,  -551, ...
      -74,   964,   600,   116, ...
     -198,   -84,  -636, -1229, ...
    -1228,  -578,  -170,  -290, ...
     -305,   -83,  -215,  -841 ...
];

X_IM = [
      558,   171,   100,   946, ...
      850,   221,   183,  -462, ...
     -611,   213,    76,  -513, ...
     -445, -1089,  -945,    62, ...
     -143,  -619,  -207,  -667, ...
     -223,   779,   684,   718, ...
      680,   140,   466,  1015, ...
      348,   136,  -263,  -959 ...
];


MIN_SIGNED_16 = -2^(HALF_WIDTH-1);
MAX_SIGNED_16 =  2^(HALF_WIDTH-1)-1;

fprintf('Número de muestras X_RE: %d\n', numel(X_RE));
fprintf('Número de muestras X_IM: %d\n', numel(X_IM));
fprintf('Número total de etapas:   %d\n', NUM_ETAPAS);
fprintf('Etapas con división /2:   %d\n', NUM_DIVISIONES);

% CONVERSIÓN DE RAW Q8.8 A VALOR DECIMAL

x = complex(double(X_RE), double(X_IM)) / DATA_SCALE;
Y = fft(x, N_POINTS);


for etapa = 1:NUM_DIVISIONES
    Y = Y / 2;
end

% CONVERTIR EL RESULTADO A RAW Q8.8


Y_RE_raw = round(real(Y) * DATA_SCALE);
Y_IM_raw = round(imag(Y) * DATA_SCALE);

fprintf('\nRango de salida RAW Q8.8:\n');

fprintf('RE mínimo = %d\n', min(Y_RE_raw));
fprintf('RE máximo = %d\n', max(Y_RE_raw));
fprintf('IM mínimo = %d\n', min(Y_IM_raw));
fprintf('IM máximo = %d\n', max(Y_IM_raw));

% CONVERSIÓN AL FORMATO HEXADECIMAL DE VIVADO
% DATA_WIDTH = 32

to_hex16 = @(v) dec2hex(mod(v, 2^16), 4);

sample_hex = strings(1, N_POINTS);

for i = 1:N_POINTS

    re_hex = to_hex16(Y_RE_raw(i));
    im_hex = to_hex16(Y_IM_raw(i));

    sample_hex(i) = strcat(im_hex, re_hex);
end


cadena_vivado = lower(strjoin(fliplr(sample_hex), ""));

LONGITUD_ESPERADA = N_POINTS * DATA_WIDTH / 4;

fprintf('\nLongitud de la cadena hexadecimal: %d\n', ...
    strlength(cadena_vivado));

fprintf('Longitud hexadecimal esperada:    %d\n', ...
    LONGITUD_ESPERADA);

fprintf('\nResultado MATLAB equivalente al escalado de Vivado:\n\n');

for i = 1:N_POINTS

    fprintf(['i = %3d, RE_RAW = %6d, IM_RAW = %6d, ' ...
             'RE_DEC = %11.8f, IM_DEC = %11.8f, HEX = %s\n'], ...
        i-1, ...
        Y_RE_raw(i), ...
        Y_IM_raw(i), ...
        real(Y(i)), ...
        imag(Y(i)), ...
        sample_hex(i));
end


fprintf('\nCadena data_out esperada en formato Vivado:\n\n');

fprintf('%s\n', char(cadena_vivado));
