"""Acertijos clásicos ya escritos para vídeo: historia en viñetas, pistas, pregunta y solución.

La IA ya no recuerda más clásicos y, cuando los cuenta ella, se le escapa la solución en la historia; estos están
escritos a mano y comprobados: nada de la narración, los rótulos, las pistas ni los emojis delata la respuesta.
scripts/acertijos.py los usa por orden al azar y solo recurre a la IA cuando ya se han hecho todos.
"""


def _a(titulo, historia, pistas, pregunta, solucion, explicacion, icono):
    return {"titulo": titulo,
            "historia": [{"narracion": n, "iconos": i, "texto": t} for n, i, t in historia],
            "pistas": pistas, "pregunta": pregunta, "solucion": solucion, "explicacion": explicacion,
            "icono": icono}


BANCO = [
    _a("¿Por qué la policía no le multa?", [
        ("Un camionero va en dirección contraria por una calle de un solo sentido, a plena luz del día.",
         ["🚚", "⛔", "🏙️"], "Dirección prohibida"),
        ("Justo en la esquina hay un policía de tráfico que lo ve pasar perfectamente.", ["👮", "👀"],
         "El policía lo ve"),
        ("El policía no toca el silbato, no lo para y no le pone ninguna multa.", ["🚫", "📝"], "Ni multa ni nada")],
       ["Es camionero", "Calle de un solo sentido", "El policía lo ve todo"], "¿Por qué no le multa?",
       "Iba andando",
       "El camionero no iba conduciendo su camión: iba andando por la acera, y caminar en sentido contrario no es "
       "ninguna infracción.", "🚶"),
    _a("¿Quién es el cirujano?", [
        ("Un padre y su hijo tienen un accidente de coche. El padre sale ileso, pero el hijo va al hospital.",
         ["🚗", "🚑", "🏥"], "El accidente"),
        ("Lo llevan al quirófano y llaman a la mayor eminencia del hospital para operarlo.", ["🛏️", "😷"],
         "Al quirófano"),
        ("Al ver al chico, la eminencia dice: «No puedo operarlo. Es mi hijo».", ["😮", "🚫"], "«Es mi hijo»")],
       ["El padre está fuera, ileso", "«Es mi hijo»"], "¿Cómo es posible?", "Es su madre",
       "La eminencia que iba a operar era la madre del chico. Muchos imaginan a un hombre al oír «cirujano» y por eso "
       "no lo ven.", "👩‍⚕️"),
    _a("¿Por qué cenan juntos después?", [
        ("Una mujer apunta a su marido y dispara sin pensárselo dos veces.", ["👩", "🎯", "🧔"], "Dispara"),
        ("Después lo mete cinco minutos bajo el agua y, al sacarlo, lo cuelga.", ["💧", "⏱️", "🪝"],
         "Agua y colgado"),
        ("Esa misma noche cenan juntos tan tranquilos, y él está perfectamente.", ["🍝", "🕯️", "😊"],
         "Cena tranquila")],
       ["Ella dispara", "Cinco minutos bajo el agua", "Él está perfectamente"], "¿Qué ha pasado?", "Es fotógrafa",
       "Le dispara una foto, la revela metiéndola en agua y la cuelga a secar. A él no le ha pasado nada.", "📷"),
    _a("¿Por qué sabe que está arruinado?", [
        ("Un hombre empuja su coche calle abajo hasta llegar a la puerta de un hotel.", ["🚗", "🏨"],
         "Empuja el coche"),
        ("Nada más pararse delante del hotel, se lleva las manos a la cabeza y suspira.", ["🤦"], "Delante del hotel"),
        ("En ese mismo instante sabe que está arruinado, aunque nadie le ha pedido dinero todavía.", ["💸", "😩"],
         "Arruinado")],
       ["Empuja el coche", "Para ante un hotel", "Sabe que está arruinado"], "¿Por qué está arruinado?",
       "Juega al Monopoly",
       "Está jugando al Monopoly: su ficha es el coche, cae en una casilla con hotel y no tiene dinero para pagar.",
       "🎲"),
    _a("¿Cómo se reparten tres peces?", [
        ("Dos madres y dos hijas se van un domingo a pescar al lago.", ["🎣", "🏞️"], "Día de pesca"),
        ("Pasan toda la mañana con la caña y, al final, pescan tres peces.", ["🐟", "🐟", "🐟"], "Tres peces"),
        ("Se reparten la pesca y cada una se lleva un pez entero, sin cortar ninguno.", ["🧺", "👍"],
         "Uno para cada una")],
       ["Dos madres", "Dos hijas", "Tres peces, uno para cada una"], "¿Cómo es posible?", "Solo son tres",
       "Son abuela, madre e hija. La madre es a la vez madre e hija, así que solo son tres personas.", "👵"),
    _a("¿Cómo no se hizo daño?", [
        ("Un hombre está pintando la fachada de su casa subido a una escalera de diez metros.", ["🪜", "🎨", "🏠"],
         "Escalera de 10 m"),
        ("De repente pierde el equilibrio, resbala y se cae de la escalera.", ["😱", "⬇️"], "Se cae"),
        ("Se levanta, se sacude los pantalones y sigue pintando sin un solo rasguño.", ["🧍", "👍"], "Ni un rasguño")],
       ["Escalera de diez metros", "Se cae", "Ni un rasguño"], "¿Cómo no se hizo nada?",
       "Estaba en el primer peldaño",
       "La escalera medía diez metros, pero él estaba en el primer peldaño, a un palmo del suelo.", "🪜"),
    _a("¿Diez días sin dormir?", [
        ("Un hombre pasa diez días seguidos sin dormir ni una sola vez.", ["📅", "🧔"], "10 días"),
        ("Trabaja, sale, hace deporte… y nunca se echa una siesta ni da una cabezada.", ["💼", "🏃"], "Sin siesta"),
        ("Aun así está fresco como una lechuga y ni siquiera tiene ojeras.", ["😃", "✨"], "Ni ojeras")],
       ["Diez días sin dormir", "Ni una siesta", "No está cansado"], "¿Cómo lo consigue?", "Duerme de noche",
       "No duerme durante el día, pero cada noche duerme sus ocho horas. «Diez días sin dormir» no dice nada de las "
       "noches.", "🌙"),
    _a("¿Llega en viernes y se va en viernes?", [
        ("Un vaquero llega al pueblo en viernes, cubierto de polvo tras un largo viaje.", ["🤠", "🏜️"],
         "Llega en viernes"),
        ("Se queda tres días en el pueblo: duerme en la posada y come en la cantina.", ["🏚️", "🍲"], "Tres días"),
        ("Y se marcha del pueblo en viernes, tan tranquilo, sin hacer nada raro.", ["🌅", "👋"], "Se va en viernes")],
       ["Llega en viernes", "Se queda tres días", "Se va en viernes"], "¿Cómo es posible?",
       "Su caballo se llama Viernes",
       "Llega y se va montado en su caballo, que se llama Viernes. Los días de la semana no tienen nada que ver.",
       "🐎"),
    _a("¿Cómo puede cumplir 20?", [
        ("Una chica le dice a su amiga: «Anteayer tenía diecisiete años».", ["👧", "💬"], "Anteayer, 17"),
        ("Y añade muy segura: «Y el año que viene cumpliré veinte».", ["🎂"], "El año que viene, 20"),
        ("Su amiga piensa que se ha liado con las cuentas, pero la chica dice toda la verdad.", ["🤔", "✅"],
         "No miente")],
       ["Anteayer tenía 17", "El año que viene, 20", "No miente"], "¿Qué día lo dice?", "El 1 de enero",
       "Lo dice el 1 de enero y cumple el 31 de diciembre: anteayer tenía 17, ayer cumplió 18, este año 19 y el que "
       "viene 20.", "📅"),
    _a("¿Se afeita 20 veces y tiene barba?", [
        ("Un hombre se afeita más de veinte veces al día, todos los días de la semana.", ["🪒", "🔁"],
         "20 afeitados"),
        ("Usa buena cuchilla, espuma y agua caliente, y nunca se deja ni un pelo.", ["🧴", "💧"], "Bien apurado"),
        ("Sin embargo, todo el mundo le ve siempre con una barba larga y espesa.", ["🧔", "❓"], "Barba larga")],
       ["Se afeita 20 veces al día", "No se deja ni un pelo", "Tiene barba"], "¿Cómo es posible?", "Es barbero",
       "Es barbero: se pasa el día afeitando a sus clientes, no a sí mismo.", "💈"),
    _a("¿Qué compra a este precio?", [
        ("En una ferretería, una mujer pregunta cuánto cuesta una cosa que necesita para su casa.",
         ["🔩", "🏪", "👩"], "En la ferretería"),
        ("El dependiente le contesta: uno cuesta un euro, y doce cuestan dos euros.", ["💶"], "Uno, 1 €; doce, 2 €"),
        ("Y ciento cuarenta y cuatro cuestan tres euros. La mujer paga los tres euros, contenta.", ["💶", "😊"],
         "144, 3 €")],
       ["Uno: 1 €", "Doce: 2 €", "Ciento cuarenta y cuatro: 3 €"], "¿Qué está comprando?",
       "Números para el portal",
       "Compra números para el portal de casa: se paga por cifra. El 1 es una cifra, el 12 son dos y el 144 son tres.",
       "🔢"),
    _a("¿Hacia dónde va el humo?", [
        ("Un tren eléctrico avanza a toda velocidad hacia el norte.", ["🚆", "⬆️"], "Hacia el norte"),
        ("Ese día sopla un viento muy fuerte, justo en dirección contraria, hacia el sur.", ["💨", "⬇️"],
         "Viento al sur"),
        ("Desde el andén, un niño señala el tren y le pregunta a su padre por el humo.", ["🧒", "👉"],
         "Desde el andén")],
       ["Va hacia el norte", "El viento sopla al sur"], "¿Hacia dónde va el humo?", "No hay humo",
       "Es un tren eléctrico: no quema nada, así que no echa humo hacia ningún lado.", "⚡"),
    _a("¿Cómo vio al perro negro?", [
        ("Un coche negro va con las luces apagadas por una carretera sin farolas.", ["🚗", "🛣️"], "Sin luces"),
        ("No hay luna en el cielo y, de pronto, un perro negro cruza la carretera.", ["🐕"], "Un perro negro"),
        ("El conductor lo ve a tiempo, frena y el perro sigue su camino tan tranquilo.", ["🛑", "🐾"],
         "Frena a tiempo")],
       ["Sin luces ni farolas", "No hay luna", "Perro negro"], "¿Cómo lo vio?", "Era de día",
       "Era de día: nadie dijo que fuera de noche. Sin luna y sin farolas, se veía perfectamente con la luz del sol.",
       "☀️"),
    _a("¿Cómo sigue leyendo a oscuras?", [
        ("Un hombre está en el salón de su casa leyendo un libro muy gordo.", ["📖", "🛋️"], "Leyendo"),
        ("De repente se va la luz en todo el edificio y la casa se queda completamente a oscuras.", ["💡", "🌑"],
         "Se va la luz"),
        ("El hombre ni se inmuta: pasa la página y sigue leyendo como si nada.", ["📄", "😌"], "Sigue leyendo")],
       ["Se va la luz", "Todo a oscuras", "Sigue leyendo"], "¿Cómo puede leer?", "Es ciego",
       "Es ciego y lee en braille, con las yemas de los dedos: le da igual que haya luz o no.", "🤚"),
    _a("¿Cómo supo que era falsa?", [
        ("Un arqueólogo excava en unas ruinas y encuentra una moneda antigua enterrada.", ["⛏️", "🏛️", "🪙"],
         "Una moneda"),
        ("La limpia con cuidado y lee la fecha grabada: «año 150 antes de Cristo».", ["🔍", "🪙"], "150 a. C."),
        ("Sin hacer ninguna prueba en el laboratorio, dice muy seguro: «Es falsa».", ["🧑‍🔬", "❌"], "«Es falsa»")],
       ["Moneda antigua", "Fecha: 150 antes de Cristo", "Ninguna prueba"], "¿Cómo lo sabe?", "Por la fecha",
       "Nadie podía saber en aquella época que faltaban 150 años para que naciera Cristo, así que ninguna moneda "
       "auténtica lleva esa fecha.", "📅"),
    _a("¿Dos niños que no son gemelos?", [
        ("Una mujer da a luz a dos niños en el hospital.", ["🏥", "👶", "👶"], "Dos bebés"),
        ("Nacen el mismo día, a la misma hora, y son hijos del mismo padre y de la misma madre.", ["📅", "⏰"],
         "Mismo día y hora"),
        ("Pero cuando la enfermera los apunta en el registro, aclara: «No son gemelos».", ["📋", "❌"],
         "No son gemelos")],
       ["Mismo día y hora", "Misma madre", "No son gemelos"], "¿Qué son?", "Trillizos",
       "Son trillizos: nació un tercer bebé. Los dos niños no son gemelos porque en realidad nacieron tres.", "👶"),
    _a("¿Cómo llega al hueso?", [
        ("Un perro tiene una cuerda de dos metros atada al collar.", ["🐕", "🪢"], "Cuerda de 2 m"),
        ("A cinco metros de él, alguien deja en el suelo un hueso enorme.", ["🦴"], "Hueso a 5 m"),
        ("El perro corre, llega hasta el hueso sin romper la cuerda y se lo come tan feliz.", ["🐕", "💨", "🦴"],
         "Llega")],
       ["Cuerda de dos metros", "Hueso a cinco metros", "No rompe la cuerda"], "¿Cómo llega?",
       "La cuerda no está atada",
       "La cuerda está atada al collar, pero el otro extremo no está atado a nada: el perro la arrastra.", "🪢"),
    _a("¿Cómo vuelve la pelota?", [
        ("Una niña coge una pelota y la lanza con todas sus fuerzas.", ["👧", "⚽"], "La lanza"),
        ("No rebota en ninguna pared, ni en el suelo, ni hay nadie que se la devuelva.", ["🧱", "🚫"],
         "Sin rebotes"),
        ("La pelota se para un instante y vuelve sola a las manos de la niña.", ["🔁", "🙌"], "Vuelve sola")],
       ["Sin rebotes", "Nadie la toca", "Vuelve sola"], "¿Cómo vuelve?", "La lanzó hacia arriba",
       "La lanzó hacia arriba: la pelota sube, se para en lo más alto y la gravedad la devuelve a sus manos.", "⬆️"),
    _a("¿Qué pesa Juan?", [
        ("Juan mide un metro ochenta y calza un cuarenta y cuatro.", ["🧍", "📏", "👟"], "1,80 y un 44"),
        ("Trabaja todas las mañanas en la carnicería del mercado de su barrio.", ["🏪", "🥩"], "Carnicero"),
        ("Un cliente se acerca al mostrador y le pregunta: «Juan, ¿usted qué pesa?».", ["🙋", "❓"], "¿Qué pesa?")],
       ["Mide 1,80", "Calza un 44", "Es carnicero"], "¿Qué pesa Juan?", "Carne",
       "Juan es carnicero: lo que pesa en la báscula todo el día es carne. La pregunta no era cuántos kilos tiene.",
       "🥩"),
    _a("¿Cien personas y ni una sola?", [
        ("Un barco enorme sale del puerto con cien pasajeros a bordo.", ["🛳️", "⚓"], "100 pasajeros"),
        ("Hay gente en la cubierta, en el comedor y en todos los camarotes.", ["👥", "🍽️"], "Lleno"),
        ("Sin embargo, el capitán asegura: «En este barco no hay ni una sola persona».", ["🧑‍✈️", "❗"],
         "«Ni una sola»")],
       ["Cien pasajeros", "Barco lleno", "«Ni una sola persona»"], "¿Cómo puede ser?", "Todos están casados",
       "No hay ninguna persona «sola», es decir, soltera: todos los pasajeros van casados.", "💍"),
    _a("¿Cómo no se le moja el pelo?", [
        ("Un hombre sale a la calle en plena tormenta, con una lluvia tremenda.", ["⛈️", "🚶"], "Tormenta"),
        ("No lleva paraguas, ni gorro, ni capucha, ni se resguarda bajo ningún portal.", ["☂️", "🚫"],
         "Sin paraguas"),
        ("Llega a casa empapado, pero no se le ha mojado ni un pelo de la cabeza.", ["🏠", "💧"],
         "Ni un pelo mojado")],
       ["Sin paraguas", "Empapado", "Ni un pelo mojado"], "¿Por qué?", "Es calvo",
       "Es calvo: no tiene ni un pelo en la cabeza, así que no se le puede mojar ninguno.", "👨‍🦲"),
    _a("¿En qué puesto vas?", [
        ("Estás corriendo una carrera popular y vas muy bien, con fuerza en las piernas.", ["🏃", "🏁"],
         "La carrera"),
        ("En la última recta aprietas y adelantas al corredor que va en segunda posición.", ["💨"],
         "Adelantas al 2.º"),
        ("Tu familia te grita desde la grada para que sigas así hasta la meta.", ["📣", "👨‍👩‍👧"], "¡Sigue!")],
       ["Adelantas al segundo", "Nadie más te adelanta"], "¿En qué puesto vas?", "Segundo",
       "Si adelantas al segundo, ocupas su lugar: vas segundo. Casi todo el mundo responde «primero» sin pensar.",
       "🥈"),
    _a("¿Cuánto te duran las pastillas?", [
        ("Vas al médico porque te duele la cabeza y te receta tres pastillas.", ["🧑‍⚕️", "💊"], "Tres pastillas"),
        ("Te dice: tómate una cada media hora, sin saltarte ninguna.", ["⏰", "💊"], "Cada media hora"),
        ("Sales de la consulta, te tomas la primera y empiezas a contar el tiempo.", ["🚪", "⏱️"], "Empiezas")],
       ["Tres pastillas", "Una cada media hora"], "¿Cuánto te duran?", "Una hora",
       "La primera la tomas al empezar, la segunda a la media hora y la tercera a la hora. Se acaban en una hora, no "
       "en hora y media.", "💊"),
    _a("¿De quién es el retrato?", [
        ("Un hombre está en su casa mirando un retrato colgado en la pared.", ["🖼️", "🧔"], "El retrato"),
        ("Un amigo le pregunta quién es, y él contesta: «Hermanos y hermanas no tengo».", ["💬"], "Sin hermanos"),
        ("«Pero el padre de este hombre es el hijo de mi padre».", ["❓"], "«El hijo de mi padre»")],
       ["No tiene hermanos", "«El hijo de mi padre»"], "¿Quién sale en el retrato?", "Su hijo",
       "Si no tiene hermanos, «el hijo de mi padre» es él mismo. Así que el padre del retrato es él: el del retrato "
       "es su hijo.", "👦"),
    _a("¿Cómo ganan los dos?", [
        ("Dos hombres pasan la tarde entera jugando al ajedrez en el parque.", ["♟️", "🌳"], "Ajedrez"),
        ("Cada uno juega cinco partidas, y en ninguna de ellas hay tablas.", ["🚫"], "5 partidas, sin tablas"),
        ("Al terminar, resulta que cada uno de los dos ha ganado tres partidas.", ["🏆", "🏆"], "Tres cada uno")],
       ["Cinco partidas cada uno", "Sin tablas", "Tres victorias cada uno"], "¿Cómo es posible?",
       "No jugaban entre ellos",
       "No jugaban el uno contra el otro: cada uno jugaba con otros rivales del parque.", "♟️"),
    _a("¿Cuántos hijos tienen?", [
        ("Un matrimonio tiene siete hijas y está muy orgulloso de su gran familia.", ["👨‍👩‍👧", "🏠"],
         "Siete hijas"),
        ("Cada una de las siete hijas tiene un hermano, y todos viven en la misma casa.", ["👦"], "Un hermano"),
        ("En las comidas de los domingos se sientan todos a la mesa con sus padres.", ["🍽️", "❓"],
         "Comida familiar")],
       ["Siete hijas", "Cada una, un hermano"], "¿Cuántos hijos son?", "Ocho",
       "Son siete hijas y un solo hijo: el hermano es el mismo para todas ellas. Ocho, no catorce.", "8️⃣"),
]


# Acertijos DIFÍCILES (desde el 17-dic-2026): los de arriba son demasiado fáciles y casi nadie comentaba. Estos son
# clásicos de lógica y de «trampa» en los que la mayoría falla al primer intento (y por eso discute en comentarios).
# Comprobados a mano: una única solución, la historia da todos los datos y nada la delata.
BANCO_DIFICIL = [
    _a("¿Qué interruptor enciende la bombilla?", [
        ("En el sótano hay tres interruptores. Solo uno enciende la bombilla del desván, tres pisos más arriba.",
         ["🎚️", "💡", "🏠"], "Tres interruptores"),
        ("Desde el sótano no se ve el desván, y no hay nadie arriba que te pueda ayudar.", ["🚪", "🙈"],
         "No se ve nada"),
        ("Puedes tocar los interruptores todo lo que quieras, pero solo puedes subir al desván una vez.",
         ["☝️", "🪜"], "Solo una subida")],
       ["Tres interruptores, una bombilla", "Desde abajo no se ve", "Solo subes una vez"], "¿Cómo sabes cuál es?",
       "Por el calor de la bombilla",
       "Enciende el primero cinco minutos y apágalo; enciende el segundo y sube. Si luce, es el segundo; si está "
       "apagada pero caliente, el primero; si está fría, el tercero.", "🌡️"),
    _a("¿Qué les dijo el sabio?", [
        ("Un rey anciano deja su reino al hijo cuyo caballo llegue el último a la ciudad.", ["👑", "🐎", "🐎"],
         "Gana el más lento"),
        ("Los dos príncipes salen a paso de tortuga. Pasan los días y ninguno se atreve a avanzar.", ["🐢", "📅"],
         "Días parados"),
        ("Un sabio les dice solo dos palabras. Los dos saltan a un caballo y salen al galope.", ["🧙", "💬", "💨"],
         "¡Al galope!")],
       ["Gana el caballo que llegue último", "Dos palabras del sabio", "Ahora corren a toda prisa"],
       "¿Qué les dijo el sabio?", "Cambiaos los caballos",
       "Cada uno monta el caballo del otro. Si llega primero, el caballo que llega antes es el de su hermano, y el "
       "suyo, que va detrás, gana.", "🔄"),
    _a("¿Qué pregunta te salva?", [
        ("Estás ante dos puertas: una lleva a la libertad y la otra a una celda para siempre.", ["🚪", "🚪"],
         "Dos puertas"),
        ("Cada puerta tiene un guardián. Uno siempre dice la verdad y el otro siempre miente.", ["💂", "💂"],
         "Verdad y mentira"),
        ("No sabes quién es quién, y solo puedes hacer una pregunta a uno de los dos.", ["❓", "☝️"],
         "Una sola pregunta")],
       ["Uno siempre miente", "El otro siempre dice la verdad", "Solo una pregunta"], "¿Qué pregunta harías?",
       "¿Cuál diría tu compañero?",
       "Pregunta a cualquiera qué puerta diría el otro que es la buena, y elige la contraria: los dos te señalan la "
       "mala.", "🔀"),
    _a("¿Cómo cruza el río sin perder nada?", [
        ("Un granjero tiene que cruzar un río con un lobo, una cabra y una col.", ["🐺", "🐐", "🥬"],
         "Lobo, cabra y col"),
        ("Su barca es tan pequeña que solo caben él y una de las tres cosas.", ["🛶", "☝️"], "Barca pequeña"),
        ("Si los deja solos, el lobo se come la cabra, y la cabra se come la col.", ["⚠️", "🐺", "🐐"],
         "Cuidado")],
       ["Solo cabe una cosa", "Lobo con cabra, no", "Cabra con col, no"], "¿Cómo lo cruza todo?",
       "La cabra va y vuelve",
       "Cruza la cabra. Vuelve y cruza el lobo, pero se trae de vuelta la cabra. Cruza la col. Vuelve solo y cruza "
       "la cabra.", "🐐"),
    _a("¿Cuántos peldaños cubrirá el agua?", [
        ("Un barco está amarrado en el puerto, con una escalera de cuerda colgando por un costado.", ["🚢", "🪜"],
         "Barco en el puerto"),
        ("Los peldaños están a veinte centímetros uno de otro, y el agua cubre justo el primero.", ["📏", "🌊"],
         "20 cm por peldaño"),
        ("Sube la marea: el agua crece veinte centímetros cada hora durante tres horas.", ["🌊", "⏱️", "⬆️"],
         "Sube la marea")],
       ["Peldaños cada 20 cm", "El agua sube 20 cm por hora", "Tres horas"], "¿Cuántos peldaños cubrirá?",
       "Solo uno",
       "El barco flota: sube con la marea, y la escalera con él. El agua seguirá cubriendo solo el primer peldaño.",
       "⛵"),
    _a("¿Cuánto pesa el ladrillo?", [
        ("Un albañil pone un ladrillo en la báscula y les suelta un acertijo a sus compañeros.",
         ["👷", "🧱", "⚖️"], "En la báscula"),
        ("Les dice: «Este ladrillo pesa exactamente un kilo más medio ladrillo». Ni más ni menos.", ["🧱", "➕"],
         "1 kilo + medio ladrillo"),
        ("Quien acierte, se libra de cargar ladrillos el resto del día. Tienen diez segundos.", ["🏋️", "😅"],
         "El premio")],
       ["Pesa un kilo más medio ladrillo", "Es un ladrillo normal"], "¿Cuánto pesa el ladrillo?", "Dos kilos",
       "Si el ladrillo pesa un kilo más su mitad, ese kilo es la otra mitad. Medio ladrillo pesa un kilo: el entero, "
       "dos.", "🧱"),
    _a("¿Cuánto cuesta el refresco?", [
        ("En el bar, un bocadillo y un refresco cuestan, entre los dos, un euro con diez.", ["🥪", "🥤", "💶"],
         "1,10 € en total"),
        ("El camarero añade que el bocadillo cuesta exactamente un euro más que el refresco.", ["🙋‍♂️", "➕"],
         "Un euro más"),
        ("Tu amigo te apuesta un café a que no lo calculas de cabeza en diez segundos.", ["☕", "🤝"],
         "Apuesta un café")],
       ["Juntos: 1,10 €", "El bocadillo, 1 € más"], "¿Cuánto cuesta el refresco?", "Cinco céntimos",
       "Si el refresco costara diez céntimos, el bocadillo costaría un euro diez y sumarían un euro veinte. Con "
       "cinco, el bocadillo vale un euro cinco y juntos, un euro diez.", "🪙"),
    _a("¿Cuánto tardan cien máquinas?", [
        ("En una fábrica, cinco máquinas hacen cinco tornillos en cinco minutos, trabajando a la vez.",
         ["🏭", "⚙️", "🔩"], "5, 5 y 5"),
        ("Todas las máquinas son iguales y trabajan siempre al mismo ritmo, sin parar.", ["⚙️", "⏱️"],
         "Mismo ritmo"),
        ("Ahora el jefe compra cien máquinas y necesita cien tornillos cuanto antes.", ["💯", "🔩"], "100 y 100")],
       ["5 máquinas, 5 tornillos, 5 minutos", "Todas al mismo ritmo"], "¿Cuántos minutos tardan?",
       "Cinco minutos",
       "Cada máquina tarda cinco minutos en hacer un tornillo. Cien máquinas a la vez hacen cien tornillos en esos "
       "mismos cinco minutos.", "⏱️"),
    _a("¿Qué día estaba medio lago cubierto?", [
        ("En un lago aparece una mancha de nenúfares que cada día dobla su tamaño.", ["🪷", "🏞️", "📈"],
         "Dobla cada día"),
        ("El día cuarenta y ocho, los nenúfares cubren el lago entero, de orilla a orilla.", ["📅", "🪷"],
         "Día 48: lleno"),
        ("Nadie se fijó en qué día cubrían justo la mitad del lago.", ["🤔", "📅"], "¿Y la mitad?")],
       ["Doblan su tamaño cada día", "Día 48: lago lleno"], "¿Qué día cubrían la mitad?", "El día 47",
       "Si cada día doblan su tamaño, el día antes de llenarlo cubrían justo la mitad: el 47, no el 24.", "🪷"),
    _a("¿Cuántos días tarda el caracol?", [
        ("Un caracol está en el fondo de un pozo de diez metros y quiere salir.", ["🐌", "🕳️"],
         "Pozo de 10 metros"),
        ("Cada día sube tres metros, pero cada noche, mientras duerme, resbala dos.", ["☀️", "⬆️", "🌙"],
         "+3 de día, −2 de noche"),
        ("Sin prisa, el caracol sigue así, día tras día, hasta llegar arriba del todo.", ["📅", "🐌"],
         "Día tras día")],
       ["Pozo de 10 metros", "Sube 3 de día", "Baja 2 de noche"], "¿Cuántos días tarda en salir?", "Ocho días",
       "Avanza un metro al día. Al acabar el séptimo está a siete metros, y el octavo sube tres y sale antes de "
       "resbalar.", "🐌"),
    _a("¿Cuántos hermanos son?", [
        ("En una familia, un chico dice: «Tengo tantos hermanos como hermanas».", ["👦", "🏠"], "Lo que dice él"),
        ("Su hermana le contesta: «Pues yo tengo el doble de hermanos que de hermanas».", ["👧", "✌️"],
         "Lo que dice ella"),
        ("Los dos dicen la verdad, aunque al principio parezca imposible que cuadre.", ["✅", "🤔"],
         "Los dos tienen razón")],
       ["Él: tantos hermanos como hermanas", "Ella: el doble de hermanos"], "¿Cuántos chicos y chicas son?",
       "Cuatro chicos y tres chicas",
       "Él ve tres hermanos y tres hermanas. Ella ve cuatro hermanos y dos hermanas: el doble. Son cuatro chicos y "
       "tres chicas.", "👨‍👩‍👧‍👦"),
    _a("¿Cuántos calcetines tienes que sacar?", [
        ("Se va la luz y tienes que vestirte a oscuras para salir corriendo de casa.", ["🌑", "⏰"],
         "A oscuras"),
        ("En el cajón hay diez calcetines negros y diez blancos, todos mezclados.", ["🧦", "🖤", "🤍"],
         "10 negros, 10 blancos"),
        ("No ves nada, pero necesitas un par del mismo color, te da igual cuál.", ["🙈", "🧦"], "Un par igual")],
       ["10 negros y 10 blancos", "Cualquier par del mismo color"], "¿Cuántos sacas como mínimo?", "Tres",
       "Con dos puede salir uno de cada color, pero el tercero será negro o blanco: seguro que hace pareja con uno "
       "de los otros.", "🧦"),
    _a("¿Cómo encuentras la moneda falsa?", [
        ("Tienes ocho monedas de oro iguales, pero una es falsa y pesa un poco menos.", ["🪙", "🪙", "🪙"],
         "8 monedas, 1 falsa"),
        ("A simple vista no se distinguen. Solo tienes una balanza de dos platos.", ["⚖️", "👀"],
         "Una balanza"),
        ("Y solo puedes usar esa balanza dos veces, ni una pesada más.", ["✌️", "⚖️"], "Dos pesadas")],
       ["8 monedas, la falsa pesa menos", "Balanza de dos platos", "Solo dos pesadas"], "¿Cómo la encuentras?",
       "Tres contra tres",
       "Pesa tres contra tres. Si se equilibran, la falsa es una de las dos que sobran: pésalas. Si no, de las tres "
       "más ligeras pon una contra otra.", "⚖️"),
    _a("¿De qué caja sacas la fruta?", [
        ("Hay tres cajas cerradas: una de manzanas, otra de naranjas y otra con las dos frutas mezcladas.",
         ["📦", "🍎", "🍊"], "Tres cajas"),
        ("Alguien ha cambiado las etiquetas a propósito y ahora todas están mal puestas.", ["🏷️", "❌"],
         "Todas mal"),
        ("Puedes sacar una sola fruta de una sola caja, sin mirar dentro de ninguna.", ["☝️", "🙈"],
         "Una sola fruta")],
       ["Todas las etiquetas están mal", "Una sola fruta, una sola caja"], "¿De qué caja la sacas?",
       "De la que pone «mezcla»",
       "Como su etiqueta está mal, solo tiene una fruta. Si sale manzana, es la de manzanas; la que pone «naranjas» "
       "es la mezcla, y la otra, naranjas.", "🏷️"),
    _a("¿Qué letra va después?", [
        ("Un examen trae una fila de letras que parece no tener sentido: U, D, T, C, C.", ["📝", "🔤"],
         "U D T C C"),
        ("Y sigue: S, S, O, N. Solo falta la siguiente letra para completarla.", ["➡️", "❓"], "S S O N …"),
        ("No es ninguna palabra ni va en orden alfabético. Pero la usas todos los días.", ["🔤", "🚫"],
         "No es el abecedario")],
       ["U D T C C S S O N", "No es el abecedario", "La usas a diario"], "¿Qué letra va después?", "La D",
       "Son las iniciales de los números: uno, dos, tres, cuatro, cinco, seis, siete, ocho, nueve… y diez.", "🔢"),
    _a("¿Por qué no habla el loro?", [
        ("Una mujer compra un loro. El vendedor le jura que repite cada palabra que oye.", ["👩", "🦜", "🏪"],
         "Un loro parlanchín"),
        ("En casa, ella le habla todos los días, le pone la radio y le canta canciones.", ["🗣️", "📻", "🎶"],
         "Le habla mucho"),
        ("Pasa un mes y el loro no ha dicho ni una palabra. Y el vendedor no mentía.", ["📅", "🤐"],
         "Ni una palabra")],
       ["Repite todo lo que oye", "Le hablan mucho", "El vendedor no mentía"], "¿Por qué no habla?",
       "El loro es sordo",
       "Es verdad que repite todo lo que oye… pero es sordo, así que no oye nada y no tiene nada que repetir.", "🦜"),
    _a("¿Cómo lanzas el huevo sin romperlo?", [
        ("Te dan un huevo crudo y te retan a lanzarlo un metro sin que se rompa.", ["🥚", "📏"], "El reto"),
        ("No puedes envolverlo, ni usar cojines, ni lanzarlo sobre nada blando, ni pedir ayuda.", ["🚫", "🛏️"],
         "Nada blando"),
        ("Tampoco vale cogerlo al vuelo. El suelo es de piedra, duro como una roca.", ["🪨", "🙌", "❌"],
         "Suelo de piedra")],
       ["Huevo crudo", "Un metro", "Nada blando"], "¿Cómo lo consigues?", "Lánzalo desde más de un metro",
       "Tíralo desde más de un metro de altura: durante el primer metro de caída no se rompe. Se rompe después, al "
       "tocar el suelo.", "🥚"),
    _a("¿Qué enciendes primero?", [
        ("Llegas de noche, muerto de frío, a una cabaña perdida en la montaña.", ["🏔️", "🛖", "🌙"],
         "Cabaña helada"),
        ("Dentro hay una vela, una lámpara de aceite y una chimenea con leña.", ["🕯️", "🪔", "🪵"],
         "Vela, lámpara, chimenea"),
        ("Rebuscas en el bolsillo y solo encuentras una cerilla. Tienes que elegir bien.", ["🧥", "☝️"],
         "Una sola")],
       ["Vela, lámpara y chimenea", "Una sola cerilla"], "¿Qué enciendes primero?", "La cerilla",
       "Antes de encender la vela, la lámpara o la chimenea, tienes que encender la cerilla.", "🔥"),
]

# Segunda tanda de difíciles (17-dic-2026), para que el banco dure más de un mes sin tirar de la IA.
BANCO_DIFICIL += [
    _a("¿Cuánto tardan en cruzar el puente?", [
        ("Cuatro amigos tienen que cruzar de noche un puente estrecho. Tardan uno, dos, cinco y diez minutos.",
         ["🌉", "🌙", "👥"], "1, 2, 5 y 10 min"),
        ("Solo tienen una linterna, y sin ella no se puede pisar el puente: está lleno de agujeros.",
         ["🔦", "☝️"], "Una linterna"),
        ("Caben como mucho dos a la vez, y cada pareja va al ritmo del más lento.", ["✌️", "🐢"],
         "Máximo dos")],
       ["Tardan 1, 2, 5 y 10 minutos", "Una linterna, máximo dos", "Van al ritmo del más lento"],
       "¿Cuál es el tiempo mínimo?", "Diecisiete minutos",
       "Cruzan el de uno y el de dos: dos minutos. Vuelve el de uno: uno. Cruzan el de cinco y el de diez: diez. "
       "Vuelve el de dos: dos. Cruzan los dos rápidos: dos. Total, diecisiete.", "🔦"),
    _a("¿Cómo mides 45 minutos?", [
        ("Tienes dos cuerdas y un mechero. Cada cuerda tarda exactamente una hora en arder entera.",
         ["🪢", "🔥", "⏱️"], "1 hora cada una"),
        ("Pero no arden a ritmo constante: un trozo puede quemarse en segundos y otro igual tardar media hora.",
         ["⚠️", "🪢"], "Ritmo irregular"),
        ("Sin reloj ni regla, tienes que medir exactamente cuarenta y cinco minutos.", ["🚫", "⌚"],
         "Sin reloj")],
       ["Cada cuerda arde en 1 hora", "Arden a ritmo irregular", "Sin reloj"], "¿Cómo lo haces?",
       "Una cuerda por los dos extremos",
       "Enciende la primera por los dos extremos y la segunda por uno. La primera se acaba en media hora; entonces "
       "enciende el otro extremo de la segunda: tarda quince minutos más.", "🪢"),
    _a("¿Cómo sacas cuatro litros?", [
        ("Estás junto a una fuente con dos garrafas vacías: una de tres litros y otra de cinco.",
         ["⛲", "🫙", "🫙"], "3 y 5 litros"),
        ("Las garrafas no tienen marcas, así que no puedes llenarlas a medias a ojo.", ["🚫", "📏"],
         "Sin marcas"),
        ("Necesitas llevarte exactamente cuatro litros de agua, ni una gota más ni una menos.", ["💧", "4️⃣"],
         "Exactamente 4")],
       ["Garrafas de 3 y 5 litros", "Sin marcas", "Agua de sobra"], "¿Cómo consigues cuatro litros?",
       "Llenando dos veces la grande",
       "Llena la de cinco y vacíala en la de tres: quedan dos. Tira la de tres y echa en ella esos dos litros. Vuelve "
       "a llenar la de cinco y completa la pequeña: en la grande quedan cuatro.", "🫙"),
    _a("¿Te quedas o cambias de puerta?", [
        ("En un concurso hay tres puertas. Detrás de una hay un coche; detrás de las otras dos, una cabra.",
         ["🚪", "🚗", "🐐"], "Tres puertas"),
        ("Eliges una. El presentador, que sabe dónde está el coche, abre siempre otra con una cabra.",
         ["🎤", "🐐"], "Abre una cabra"),
        ("Y te ofrece cambiar tu puerta por la que queda cerrada. El coche puede ser tuyo.", ["🔄", "❓"],
         "¿Cambias?")],
       ["Un coche y dos cabras", "El presentador sabe dónde está", "Siempre abre una cabra"],
       "¿Te quedas o cambias?", "Cambiar",
       "Con tu primera elección aciertas una vez de cada tres. Las otras dos, el coche está en las otras puertas y "
       "el presentador te quita la mala: si cambias, ganas dos de cada tres.", "🚗"),
    _a("¿Cuántos años tiene el hijo?", [
        ("Un padre y su hijo, juntos, suman treinta y seis años.", ["👨", "👦", "🎂"], "Suman 36"),
        ("El padre tiene exactamente treinta años más que su hijo.", ["👨", "➕"], "30 años más"),
        ("La mayoría contesta de cabeza en un segundo, muy segura de sí misma.", ["⚡", "🙋"],
         "Respuesta rápida")],
       ["Suman 36 años", "El padre tiene 30 más"], "¿Cuántos años tiene el hijo?", "Tres años",
       "Si el hijo tuviera seis, el padre tendría treinta y seis y sumarían cuarenta y dos. Con tres, el padre tiene "
       "treinta y tres, y juntos, treinta y seis.", "👦"),
    _a("¿Cómo se llama la quinta hija?", [
        ("El padre de María tiene cinco hijas, y a todas les puso nombres muy parecidos.",
         ["👨", "👧", "5️⃣"], "Cinco hijas"),
        ("La primera se llama Nana; la segunda, Nene; la tercera, Nini, y la cuarta, Nono.", ["🔤", "👧"],
         "Nana, Nene, Nini, Nono"),
        ("Falta la quinta. Mucha gente cree que ya sabe cómo sigue la serie.", ["❓", "👧"], "¿Y la quinta?")],
       ["Padre de María", "Nana, Nene, Nini, Nono"], "¿Cómo se llama la quinta?", "María",
       "Lo dice la primera frase: es el padre de María. La quinta hija es ella.", "👧"),
    _a("¿Cuánto recorre la polilla?", [
        ("En una estantería hay dos tomos de una enciclopedia, de pie y en orden: el uno a la izquierda del dos.",
         ["📚", "1️⃣", "2️⃣"], "Tomo 1 y tomo 2"),
        ("Las páginas de cada tomo miden cuatro centímetros de grosor, y cada tapa, medio centímetro.",
         ["📏", "📕"], "4 cm + tapas"),
        ("Una polilla perfora en línea recta desde la primera página del tomo uno hasta la última del tomo dos.",
         ["🦋", "➡️"], "Primera a última")],
       ["Tomo 1 a la izquierda del 2", "Páginas: 4 cm por tomo", "Tapas: medio centímetro"],
       "¿Cuántos centímetros recorre?", "Un centímetro",
       "Con los libros de pie, la primera página del tomo uno queda a su derecha, junto al tomo dos, y la última "
       "del dos, a su izquierda. Solo atraviesa dos tapas: un centímetro.", "📚"),
    _a("¿Qué saco tiene las monedas falsas?", [
        ("Tienes diez sacos llenos de monedas. Las buenas pesan diez gramos cada una.",
         ["💰", "🪙", "🔟"], "Diez sacos"),
        ("En uno de los sacos todas las monedas son falsas y pesan un gramo más: once.", ["⚠️", "🪙"],
         "Un saco falso"),
        ("Tienes una báscula que marca el peso exacto, pero solo puedes usarla una vez.", ["⚖️", "☝️"],
         "Una sola pesada")],
       ["Buenas: 10 g, falsas: 11 g", "Un saco entero es falso", "Una sola pesada"],
       "¿Cómo lo averiguas?", "Una moneda del primero, dos del segundo…",
       "Saca una moneda del primer saco, dos del segundo, y así hasta diez del décimo. Si fueran buenas pesarían "
       "550 gramos: cada gramo de más es el número del saco falso.", "⚖️"),
    _a("¿Dónde está el euro que falta?", [
        ("Tres amigos pagan una habitación de hotel de treinta euros: diez cada uno.",
         ["🏨", "👥", "💶"], "30 €"),
        ("El recepcionista ve que costaba veinticinco y manda al botones a devolver cinco. Él se queda dos y "
         "devuelve uno a cada amigo.", ["🛎️", "🤫"], "Devuelven 5"),
        ("Cada uno ha pagado nueve: veintisiete. Más los dos del botones, veintinueve. ¿Y el otro euro?",
         ["🧮", "❓"], "¿27 + 2 = 29?")],
       ["Pagan 30 €", "Costaba 25 €", "El botones se queda 2 €"], "¿Dónde está el euro?",
       "No falta ninguno",
       "La cuenta está mal hecha: los veintisiete que pagaron ya incluyen los dos del botones, veinticinco del hotel "
       "y dos de él. Hay que sumar los tres devueltos: treinta.", "💶"),
    _a("¿Cuántas velas puedes encender?", [
        ("Un farero guarda los restos de cera de las velas que se gastan.", ["🕯️", "🏠"], "Restos de cera"),
        ("Con los restos de siete velas gastadas puede fabricar una vela nueva, igual que las demás.",
         ["7️⃣", "➡️", "🕯️"], "7 restos = 1 vela"),
        ("Hoy tiene cuarenta y nueve restos y quiere aprovecharlos al máximo.", ["🔢", "💡"], "49 restos")],
       ["7 restos hacen una vela", "Tiene 49 restos"], "¿Cuántas velas puede encender en total?", "Ocho",
       "Con cuarenta y nueve restos hace siete velas. Al gastarse, dejan siete restos más, con los que hace una "
       "octava.", "🕯️"),
    _a("¿Cuánto tarda en dar las doce?", [
        ("El reloj de la plaza da las seis: seis campanadas.", ["🕰️", "🔔", "6️⃣"], "Seis campanadas"),
        ("Desde la primera campanada hasta la sexta pasan exactamente cinco segundos.", ["⏱️", "5️⃣"],
         "Cinco segundos"),
        ("A mediodía, el mismo reloj da las doce, al mismo ritmo de siempre.", ["☀️", "🔔"], "Las doce")],
       ["6 campanadas en 5 segundos", "Mismo ritmo"], "¿Cuánto tarda en dar doce?", "Once segundos",
       "Entre seis campanadas hay cinco esperas de un segundo. Entre doce hay once esperas: once segundos, no diez.",
       "🔔"),
    _a("¿Cómo partes la tarta en ocho?", [
        ("Tienes una tarta redonda y ocho invitados a tu cumpleaños.", ["🎂", "👥"], "Ocho invitados"),
        ("Quieres ocho trozos exactamente iguales, pero solo puedes hacer tres cortes rectos.", ["🔪", "3️⃣"],
         "Tres cortes"),
        ("Y no vale mover ni apilar los trozos entre corte y corte.", ["🚫", "🍰"], "Sin moverlos")],
       ["8 trozos iguales", "Solo 3 cortes rectos", "Sin mover los trozos"], "¿Cómo la cortas?",
       "Dos cortes en cruz y uno horizontal",
       "Dos cortes de arriba abajo, en cruz, dan cuatro trozos. El tercero, en horizontal por la mitad de la altura, "
       "parte cada uno en dos: ocho.", "🎂"),
    _a("¿Cuántos nueves pinta?", [
        ("Un pintor tiene que numerar las cien puertas de un hotel, de la uno a la cien.",
         ["🖌️", "🚪", "💯"], "Puertas 1 a 100"),
        ("Pinta cada número cifra a cifra, con una plantilla para cada dígito.", ["🔢", "🎨"], "Cifra a cifra"),
        ("Su jefe le pregunta cuántos nueves va a necesitar pintar en total.", ["🙋‍♂️", "9️⃣"],
         "¿Cuántos nueves?")],
       ["Del 1 al 100", "Cifra a cifra"], "¿Cuántos nueves pinta?", "Veinte",
       "Diez en las unidades: nueve, diecinueve… hasta noventa y nueve. Y otros diez en las decenas, del noventa al "
       "noventa y nueve. Veinte.", "9️⃣"),
    _a("¿Cómo haces cuatro triángulos?", [
        ("Te dan seis palillos iguales, todos del mismo largo.", ["🥢", "6️⃣"], "Seis palillos"),
        ("El reto es formar cuatro triángulos iguales, con los lados del tamaño de un palillo.", ["🔺", "4️⃣"],
         "Cuatro triángulos"),
        ("No puedes romperlos, doblarlos ni cruzarlos. Casi todos lo intentan sobre la mesa.", ["🚫", "✂️"],
         "Sin romper")],
       ["Seis palillos", "Cuatro triángulos iguales", "Sin romperlos"], "¿Cómo lo haces?",
       "Una pirámide",
       "En plano es imposible. Haz un triángulo en la mesa y levanta los otros tres palillos hasta juntarlos en una "
       "punta: una pirámide de cuatro caras triangulares.", "🔺"),
    _a("¿Cuántos animales llevó Moisés?", [
        ("En un concurso de la tele, la presentadora lanza una pregunta rápida.", ["📺", "🎤"], "Pregunta rápida"),
        ("¿Cuántos animales de cada especie metió Moisés en el arca?", ["🛶", "🦒", "🐘"],
         "¿Cuántos de cada?"),
        ("El concursante pulsa el botón al instante, convencido de que sabe la respuesta.", ["🔴", "⚡"],
         "Pulsa enseguida")],
       ["Moisés", "El arca", "Animales de cada especie"], "¿Cuántos metió Moisés?", "Ninguno: fue Noé",
       "El del arca no fue Moisés: fue Noé. Casi todo el mundo contesta «dos» sin darse cuenta del cambio.", "🛶"),
    _a("¿Cuántas ovejas le quedan?", [
        ("Un pastor tiene diecisiete ovejas en su cercado.", ["👨‍🌾", "🐑", "🏡"], "17 ovejas"),
        ("Una noche de tormenta se rompe la valla y se le escapan todas menos nueve.", ["⛈️", "🐑", "💨"],
         "Se escapan"),
        ("Por la mañana, el pastor cuenta las que siguen dentro del cercado.", ["☀️", "🔢"], "A contar")],
       ["Tenía 17", "Se escapan todas menos 9"], "¿Cuántas le quedan?", "Nueve",
       "Si se escapan todas menos nueve, quedan nueve. Mucha gente resta diecisiete menos nueve y dice ocho.", "🐑"),
    _a("¿Hasta dónde entra el perro?", [
        ("Un perro sale a correr en línea recta por un bosque enorme.", ["🐕", "🌲", "🌲"], "Un perro"),
        ("El bosque es perfectamente redondo y mide diez kilómetros de punta a punta.", ["⭕", "📏"],
         "10 km de ancho"),
        ("El perro corre sin parar, sin girar nunca, de un extremo al otro.", ["➡️", "💨"], "Sin girar")],
       ["Bosque redondo", "10 km de punta a punta", "En línea recta"], "¿Cuánto se adentra en el bosque?",
       "Hasta la mitad",
       "Cinco kilómetros. A partir de la mitad ya no está entrando en el bosque: está saliendo de él.", "🌲"),
    _a("¿Cuántas manzanas tienes?", [
        ("Encima de la mesa de la cocina hay tres manzanas rojas.", ["🍎", "🍎", "🍎"], "Tres manzanas"),
        ("Pasas por allí y te llevas dos al bolsillo.", ["✋", "🍎", "🍎"], "Te llevas dos"),
        ("Tu madre pregunta desde el salón cuántas manzanas quedan y cuántas tienes tú.", ["👩", "❓"],
         "La pregunta")],
       ["Había tres", "Te llevas dos"], "¿Cuántas tienes tú?", "Dos",
       "En la mesa queda una, pero tú tienes las dos que te has llevado. Casi todos responden una.", "🍎"),
    _a("¿Cuánto tarda en cruzar el túnel?", [
        ("Un tren de un kilómetro de largo llega a un túnel que también mide un kilómetro.",
         ["🚆", "🚇", "📏"], "1 km y 1 km"),
        ("Va a velocidad constante: un kilómetro por minuto, sin frenar.", ["⏱️", "➡️"], "1 km por minuto"),
        ("Hay que contar desde que entra la locomotora hasta que sale el último vagón.", ["🚂", "🏁"],
         "Del primero al último")],
       ["Tren de 1 km", "Túnel de 1 km", "1 km por minuto"], "¿Cuánto tarda en cruzarlo entero?",
       "Dos minutos",
       "Cuando la locomotora sale, a un minuto, el último vagón está entrando. Le falta otro kilómetro: dos minutos.",
       "🚆"),
    _a("¿Cuántos meses tienen 28 días?", [
        ("Un profesor escribe una pregunta en la pizarra el primer día de clase.", ["👨‍🏫", "📝"],
         "En la pizarra"),
        ("Dice que el que acierte se libra de los deberes de toda la semana.", ["📚", "🎉"], "El premio"),
        ("Medio aula levanta la mano a la vez con la misma respuesta. Y se equivoca.", ["🙋", "🙋‍♀️"],
         "Medio aula falla")],
       ["Pregunta trampa", "Medio aula falla"], "¿Cuántos meses tienen 28 días?", "Los doce",
       "Todos los meses tienen, como mínimo, veintiocho días. Febrero es el único que tiene solo veintiocho.", "📅"),
]
