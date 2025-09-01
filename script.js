const display = document.querySelector('.display');
const buttons = document.querySelectorAll('button');

let currentInput = '';

buttons.forEach(button => {
    button.addEventListener('click', () => {
        const value = button.textContent;

        if (value === '=') {
            try {
                currentInput = eval(currentInput);
                display.value = currentInput;
            } catch (error) {
                display.value = 'Error';
            }
        } else if (value === 'AC') {
            currentInput = '';
            display.value = '';
        } else if (value === '+/-') {
            currentInput = (parseFloat(currentInput) * -1).toString();
            display.value = currentInput;
        } else {
            currentInput += value;
            display.value = currentInput;
        }
    });
});