const button = document.querySelector('#run')
const status = document.querySelector('#status')
const steps = [...document.querySelector('#timeline').children]

button.addEventListener('click', async () => {
  button.disabled = true
  steps.forEach(step => { step.hidden = true })
  for (const step of steps) {
    step.hidden = false
    status.textContent = step.textContent
    await new Promise(resolve => window.setTimeout(resolve, 800))
  }
  button.disabled = false
})
