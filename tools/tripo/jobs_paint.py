A = "Image 1 is the finished character. Image 2 is a plain grey clay sculpture of the same character "
B = (" Paint the sculpture of image 2 in full colour with the same hair, clothes, colours and materials as the character of image 1. "
     "Keep exactly the same silhouette, pose, framing and sculpted shapes as image 2, only add colour and small painted details. "
     "Soft even studio lighting without cast shadows, plain pure white background, no text.")
T = ("Image 1 is a finished cartoon character seen from the front. Image 2 is a plain grey clay turnaround of the same character: left profile, "
     "back view and right profile side by side. Paint the three clay figures of image 2 in full colour with exactly the same hair, skin, clothes, "
     "boots, colours and materials as the character of image 1. The figure in the middle is seen from behind: only the back of the head and the back "
     "of the clothes, no face. Keep exactly the same positions, sizes, silhouettes, poses and sculpted shapes as image 2, only add colour and small painted "
     "details. Soft even studio lighting without cast shadows, plain pure white background, no text.")
JOBS = {
 "paint_turn": T,
 "paint_front": A + "seen from the front." + B + " Same face, same eyes and same smile as image 1.",
 "paint_back": A + "seen from behind." + B + " We see the back of the head, the back of the clothes and the heels of the boots. The face is not visible.",
 "paint_left": A + "seen from the side, in profile, facing left." + B,
 "paint_right": A + "seen from the side, in profile, facing right." + B,
}
