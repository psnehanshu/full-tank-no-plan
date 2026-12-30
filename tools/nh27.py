"""What the road looks like, written down station by station (one station every 50 m, 1 = Jalukbari flyover, 149 = Garchuk flyover).
Observed from street-level photos; only measurements and descriptions are kept here, no imagery."""
LIFT=[(-9,7),(1,7),(7.8,7),(13.2,0),(89.6,0),(92.6,6.4),(107.2,6.4),(110,0),(138.7,0),(141.6,6.4),(170,6.4)]   # deck height above ground
OPENINGS=[(6.9,8.1),(99.7,101.2),(148.6,150.2)]                                                                       # roads pass underneath here
MEDIAN=[(-9,.55),(8.3,.55),(9.3,2.4),(13.3,2.4),(14.3,.8),(15.6,1.4),(16.6,2.1),(32.0,2.1),(33.2,.55),(170,.55)]     # half width
SERVICE_L=[(-9,13.6),(15.4,58.5),(62.9,170)]                                                                       # service roads
SERVICE_R=[(-9,13.2),(16.4,170)]
# edge treatments: (from, to, kind)
LEFT=[(-9,12.7,'jersey pipe'),(12.9,14.7,'jersey'),(15.9,20.1,'jersey'),(20.2,23.4,'kerb'),(23.5,25,'jersey'),(25,28.6,'kerb'),(28.6,32.3,'kerb wbeam'),(32.3,57,'kerb'),(57,57.8,'kerb hoard'),
 (58.9,62.6,'jersey'),(62.6,71.4,'kerb'),(73.3,74.9,'jersey'),(74.9,89.2,'kerb'),(89.2,90.6,'kerb wbeam'),(90.6,109.5,'jersey panel'),(109.5,111.7,'kerb wbeam'),(112.8,137.3,'kerb'),(138.7,139.8,'kerb wbeam'),(139.8,170,'jersey panel')]
MID=[(-9,3.4,'faded'),(3.4,8.5,'faded pipe'),(9.6,13.4,'planted trees'),(13.4,14.7,'planted posts'),(16,17,'planted fence'),(17,22.4,'planted guards'),(22.4,28.2,'planted guards wbeamR'),(28.2,32.4,'planted guards'),
 (33,36.4,'plain'),(36.4,58,'jersey railing tan'),(58,75,'jersey railing brown'),(75,89.5,'jersey railing dark'),(89.5,110.7,'jersey posts'),(110.7,138.7,'jersey railing dark'),(138.7,170,'jersey posts')]
RIGHT=[(-9,12.6,'jersey pipe'),(16.4,36,'jersey'),(36,89.4,'kerb'),(90.6,109.5,'jersey panel'),(110.5,137.6,'kerb'),(139.8,170,'jersey panel')]
WATER=[(41.4,42.6),(46.7,51.8),(74.6,76),(6,6.6)]                       # standing water along the left kerb
GUARDS=[(20.2,23.4,.6),(25,28.6,.5),(37.5,56,1.),(63.5,71,1.),(74.9,87,1.),(113.3,137,.9)]   # green tree guards on the left verge, density
FOREST=[(9.5,14.2,'R'),(43.6,45,'L'),(50,63,'L')]                        # trees or a wooded hill right beside the road
GANTRY=[(9.85,'S','green',['sign_nh','sign_airport']),(16.55,'S','green',['sign_garchuk','sign_ahead']),(16.75,'N','blue',['sign_jalukbari'])]   # station, carriageway, frame colour, boards
SIGNS=[(13.45,'M','board'),(85.7,'L','board'),(86.35,'L','blue'),(106.6,'L','s80'),(135.4,'L','s40')]
BILL=[   # billboards: station, side, offset, width, height, height of the lower edge, face
 (4.2,'L',30,13,9,9,'black'),(5.45,'L',28,12,9,10,'black'),(5.05,'L',27,12,6,5,'ad2'),(14.75,'L',30,8,6,9,'ad0'),(15.35,'L',27,9,14,3,'lattice'),(16.1,'L',30,7,9,10,'ad3'),(16.45,'L',27,10,8,9,'ad1'),(19.0,'M',0,9,4.6,8,'ad4'),(21.3,'M',0,7,4,9,'lattice'),
 (26.6,'M',0,8,4,9,'lattice'),(31.9,'L',29,7,6,8,'ad5'),(32.35,'L',27,6,8,6,'ad2'),(55.9,'R',34,8,6,12,'ad0'),(56.75,'R',31,8,7,14,'ad4'),(71.7,'R',30,7,10,10,'ad3'),(70.9,'R',31,6,9,9,'ad0'),(69.6,'R',36,7,10,9,'black'),(78.6,'R',31,9,14,4,'ad5'),
 (88.9,'L',29,7,4,9,'lattice'),(97.6,'L',29,15,9,10,'ad1'),(101.0,'L',36,14,10,12,'lattice'),(102.75,'L',33,13,9,13,'lattice'),(102.8,'L',30,6,7,11,'ad3'),(103.6,'L',28,8,12,9,'ad0'),(113.7,'L',31,13,10,6,'lattice'),(143.9,'R',34,13,12,8,'lattice'),(149.8,'R',36,10,10,8,'lattice')]
RED=[(107.2,'go'),(108.13,'go'),(109.12,'goslow')];BARS=(110.1,111.7);HATCH=(113.05,113.9);GORE=(9.1,9.75)
SHEDWALL=[(118.3,119.6,'L','red'),(119.7,126,'L','ads'),(75.05,75.7,'L','blue')]
