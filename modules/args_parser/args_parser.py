import os
import sys

from module import Module

class KyssArgsParser(Module):

	def parse(self, parser):
		self.log("Parsing args...")
		# Please add here other args
		return parser.parse_args()
