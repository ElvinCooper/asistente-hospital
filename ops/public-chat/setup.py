import os,re,getpass,pathlib
os.umask(0o077)
p=pathlib.Path.home()/'.config/hospital-public/turnstile.env'
def read_key(label, site=False):
    while True:
        value=getpass.getpass(label+' (oculta, pega y pulsa Enter): ').strip()
        if not value:
            reason='El campo llegó vacío. Prueba a pegar con Ctrl+Mayús+V.'
        elif re.fullmatch(r'[123]x(?:0{20}(?:AA|AB|BB|FF)|0{31}AA)',value):
            reason='Es una clave de prueba de Cloudflare. Usa la del widget de hospital.elvindev.com.'
        elif not value.isascii() or not value.isprintable() or ' ' in value or any(c in value for c in ['"', "'", '…']):
            reason='Copia solo el valor completo con el botón de copiar, sin etiquetas ni comillas.'
        elif len(value)<16:
            reason='El valor parece incompleto. Vuelve a copiarlo desde el panel.'
        elif site and not re.fullmatch(r'[A-Za-z0-9_-]{16,100}',value):
            reason='Formato de Site Key incompatible. Copia la clave pública del widget.'
        elif not site and value==public_key:
            reason='Pegaste la misma clave dos veces. Copia la Secret Key.'
        else:
            return value
        print(label+' — '+reason)

if p.exists():
    raise SystemExit('Ya hay una configuración guardada. No se sobrescribió.')
public_key=read_key('Site Key',True)
site=public_key
secret=read_key('Secret Key')
with p.open('x') as f:
    f.write(f'SITE_KEY={site}\nSECRET_KEY={secret}\n')
print('Claves guardadas. El acceso público sigue cerrado.')
